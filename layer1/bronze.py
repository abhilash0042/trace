"""Bronze views over the pinned release, then exact row-count checks."""

from __future__ import annotations

import duckdb

from layer1.config import Settings
from layer1.source_catalog import CATALOG, EXPECTED_TOTAL_ROWS


def connect(settings: Settings) -> duckdb.DuckDBPyConnection:
    settings.work_dir.mkdir(parents=True, exist_ok=True)
    settings.temp_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(settings.work_dir / "layer1.duckdb"))
    con.execute(f"SET memory_limit = '{settings.duckdb_memory_limit}'")
    con.execute(f"SET threads = {int(settings.duckdb_threads)}")
    temp = _sql_path(settings.temp_dir)
    con.execute(f"SET temp_directory = '{temp}'")
    return con


def _sql_path(path) -> str:
    return str(path).replace("\\", "/").replace("'", "''")


def _view_sql(name: str, source, kind: str) -> str:
    location = _sql_path(source)
    if kind == "csv":
        return (
            f"CREATE OR REPLACE VIEW {name} AS "
            f"SELECT * FROM read_csv('{location}', header = true, all_varchar = true, "
            f"nullstr = '', encoding = 'utf-8')"
        )
    if kind == "parquet":
        glob = _sql_path(source / "*" / "*.parquet")
        return (
            f"CREATE OR REPLACE VIEW {name} AS "
            f"SELECT * EXCLUDE (year) FROM read_parquet('{glob}', "
            f"hive_partitioning = true, union_by_name = true)"
        )
    raise ValueError(f"unknown source kind {kind}")


def ensure_views(settings: Settings, con: duckdb.DuckDBPyConnection) -> None:
    """Register bronze views on an open connection. Does not recount rows."""
    for name, relative, kind, _expected in CATALOG:
        con.execute(_view_sql(name, settings.source_dir / relative, kind))


def run_bronze(settings: Settings) -> dict:
    """Register one view per catalog table and require the pinned row counts."""
    con = connect(settings)
    counts: list[dict] = []
    mismatches: list[dict] = []
    try:
        for name, relative, kind, expected in CATALOG:
            source = settings.source_dir / relative
            con.execute(_view_sql(name, source, kind))
            observed = con.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
            row = {"table": name, "expected": expected, "observed": int(observed)}
            counts.append(row)
            if observed != expected:
                mismatches.append(row)
    finally:
        con.close()
    total = sum(row["observed"] for row in counts)
    status = "ok" if not mismatches and total == EXPECTED_TOTAL_ROWS else "failed"
    return {
        "stage": "bronze",
        "check": "DQ-001",
        "status": status,
        "tables": len(counts),
        "observed_total_rows": total,
        "expected_total_rows": EXPECTED_TOTAL_ROWS,
        "mismatches": mismatches,
        "counts": counts,
    }
