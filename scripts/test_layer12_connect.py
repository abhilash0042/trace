"""Prove Layer 2 is pinned to the published Layer 1 release.

Bronze exam populations stay on the raw files. Person reads and the Quebec
list use the gold tables. A wrong pointer is refused.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from layer2.connect import (
    CURRENT,
    EXPECTED_C360_ROWS,
    EXPECTED_RELEASE_ID,
    ReleaseError,
    _require_release,
    _verify_hashes,
    connect,
    connection_pin,
)
from layer2.gold import gold_person, province_expr, quebec_broken_promises


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def test_pin_rejects_a_bad_release() -> None:
    good = {
        "release_id": EXPECTED_RELEASE_ID,
        "status": "valid",
        "gate_A": True,
        "as_of_date": "2026-09-28",
        "source": {"archive_sha256": "450703a5f5f131c1bca656ea4933b88aa8761d708369bdba5e4ed36dd7a932db"},
        "products": [{"name": "c360_customer", "rows": EXPECTED_C360_ROWS}],
    }
    pointer = {"release_id": EXPECTED_RELEASE_ID}
    _require_release(pointer, good, EXPECTED_C360_ROWS)

    bad_cases = [
        ("wrong id", {**pointer, "release_id": "other"}, good, EXPECTED_C360_ROWS),
        ("degraded", pointer, {**good, "status": "degraded"}, EXPECTED_C360_ROWS),
        ("gate off", pointer, {**good, "gate_A": False}, EXPECTED_C360_ROWS),
        ("sha", pointer, {**good, "source": {"archive_sha256": "0" * 64}}, EXPECTED_C360_ROWS),
        ("count", pointer, good, EXPECTED_C360_ROWS - 1),
    ]
    for name, bad_pointer, manifest, rows in bad_cases:
        try:
            _require_release(bad_pointer, manifest, rows)
        except ReleaseError:
            continue
        raise AssertionError(f"{name} was accepted")


def test_bad_file_hash() -> None:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "x.parquet").write_bytes(b"not a parquet file")
        try:
            _verify_hashes(
                root,
                {"products": [{"name": "x", "path": "x.parquet", "sha256": "0" * 64}]},
            )
        except ReleaseError as exc:
            check("x" in str(exc), str(exc))
        else:
            raise AssertionError("bad hash was accepted")
        try:
            _verify_hashes(
                root,
                {"products": [{"name": "x", "path": "../x.parquet", "sha256": "0" * 64}]},
            )
        except ReleaseError:
            return
        raise AssertionError("path escape was accepted")


def test_live_release(con) -> None:
    counted = con.execute("SELECT count(*) FROM gold.c360_customer").fetchone()[0]
    check(counted == EXPECTED_C360_ROWS, f"c360 rows {counted}")
    same = con.execute("SELECT count(*) FROM c360_customer").fetchone()[0]
    check(same == counted, "unqualified gold view drifted")
    bronze = con.execute("SELECT count(*) FROM bronze.promises_to_pay").fetchone()[0]
    plain = con.execute("SELECT count(*) FROM promises_to_pay").fetchone()[0]
    check(bronze == plain and bronze > 0, "bronze promise view missing")
    open_book = con.execute(
        "SELECT count(*) FROM collections_cases WHERE outcome IS NULL"
    ).fetchone()[0]
    check(open_book == 96000, f"raw open book is {open_book}, expected 96000")
    pin = connection_pin(con)
    check(pin.gold_open_book == 95981, f"gold open book is {pin.gold_open_book}")
    check(pin.unlinked_cases == 2842, f"unlinked cases {pin.unlinked_cases}")


def test_person_and_list(con) -> None:
    sample = con.execute(
        """
        SELECT golden_id
        FROM gold.c360_customer
        WHERE province_code = 'QC' AND identity_status = 'crm_anchored'
        LIMIT 1
        """
    ).fetchone()[0]
    person = gold_person(con, sample)
    check(person is not None, "missing person")
    check(person.row["golden_id"] == sample, "person id drifted")
    check(person.identity_status == "crm_anchored", person.identity_status)
    check(person.contact_scheduling_enabled is False, "scheduling should be off")
    check(person.historical_features_enabled is False, "history should be off")
    check(any("2,842" in line for line in person.coverage), "coverage missed unlinked cases")
    check(gold_person(con, "G-not-a-person") is None, "unknown id returned a row")

    ids = quebec_broken_promises(con)
    check(len(ids) == len(set(ids)), "duplicate golden ids")
    check(len(ids) > 4430, f"Quebec aliases were dropped: {len(ids)}")
    con.execute("CREATE TEMP TABLE qc_ids (golden_id VARCHAR)")
    con.executemany("INSERT INTO qc_ids VALUES (?)", [(golden_id,) for golden_id in ids])
    codes = dict(
        con.execute(
            """
            SELECT c.province_code, count(*)
            FROM qc_ids i
            JOIN c360_customer c ON c.golden_id = i.golden_id
            GROUP BY 1
            """
        ).fetchall()
    )
    check(set(codes) <= set(_alias_codes()), f"unexpected provinces {codes}")
    check(codes.get("PQ", 0) > 0 and codes.get("Quebec", 0) > 0, codes)
    spot = ids[:5]
    for golden_id in spot:
        row = con.execute(
            f"""
            SELECT {province_expr("c.province_code")} AS province,
                   k.dpd,
                   p.status
            FROM c360_customer c
            JOIN case_registry k ON k.golden_id = c.golden_id
            JOIN promise_event p ON p.case_id = k.case_id AND p.golden_id = c.golden_id
            WHERE c.golden_id = ?
              AND k.dpd >= 60
              AND p.status = 'broken'
              AND (k.outcome IS NULL OR k.outcome = '')
            LIMIT 1
            """,
            [golden_id],
        ).fetchone()
        check(row is not None and row[0] == "QC" and row[1] >= 60 and row[2] == "broken", f"{golden_id} {row}")


def test_pointer_file_is_refused(con) -> None:
    original = CURRENT.read_text(encoding="utf-8")
    try:
        CURRENT.write_text(
            json.dumps({"release_id": "not-the-release", "directory": "layer1-asof-2026-09-28-r2"}),
            encoding="utf-8",
        )
        try:
            connect()
        except ReleaseError as exc:
            check("not-the-release" in str(exc), str(exc))
        else:
            raise AssertionError("bad pointer was accepted")
    finally:
        CURRENT.write_text(original, encoding="utf-8")
    restored = connect()
    check(
        restored.execute("SELECT count(*) FROM gold.c360_customer").fetchone()[0] == EXPECTED_C360_ROWS,
        "restore failed",
    )
    restored.close()
    con.execute("SELECT 1").fetchone()


def _alias_codes() -> set[str]:
    return {"QC", "Quebec", "PQ"}


def main() -> None:
    test_pin_rejects_a_bad_release()
    test_bad_file_hash()
    print("pin checks ok", flush=True)
    con = connect()
    test_live_release(con)
    print("live release ok", flush=True)
    test_person_and_list(con)
    print("person and Quebec list ok", flush=True)
    test_pointer_file_is_refused(con)
    print("bad pointer refused", flush=True)
    con.close()
    print("passed")


if __name__ == "__main__":
    main()
