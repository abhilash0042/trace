"""Write the schema handoff. Two fictional people, the real column names.

This directory is not the Maple population and it does not move out/CURRENT.json.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb

from layer1.config import AS_OF_DATE, IDENTITY_RULE_VERSION, ROOT
from layer1.contracts import c360_columns, product_columns, products, release_schema, schema_catalog
from layer1.identity.allocation import golden_id

FIXTURE_DIR = ROOT / "fixtures" / "interface"
FIXTURE_SALT = "fixture-interface-v1"
RELEASE_ID = "fixture-interface-v4"
RUN_ID = "fixture-interface-v4"


def _qid(anchor: str) -> str:
    return golden_id(FIXTURE_SALT, anchor)


def write_fixture(target: Path | None = None) -> Path:
    destination = target or FIXTURE_DIR
    destination.mkdir(parents=True, exist_ok=True)
    anchored = _qid("CRM:MAB-FIXTURE-1")
    product_only = _qid("CARDS:CXFIXTURE2")
    con = duckdb.connect()
    try:
        _write_c360(con, destination, anchored, product_only)
        _write_supporting(con, destination, anchored, product_only)
    finally:
        con.close()
    catalog = schema_catalog()
    manifest = _manifest(destination, catalog)
    _require_schema(manifest)
    manifest_path = destination / "RELEASE.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    pointer = {
        "release_id": RELEASE_ID,
        "manifest_path": "RELEASE.json",
        "manifest_sha256": digest,
        "schemas": catalog,
    }
    (destination / "CURRENT.json").write_text(json.dumps(pointer, indent=2) + "\n", encoding="utf-8")
    return destination


def _write_c360(con: duckdb.DuckDBPyConnection, destination: Path, anchored: str, product_only: str) -> None:
    columns = c360_columns()
    declarations = ", ".join(f"{column['name']} {column['type']}" for column in columns)
    con.execute(f"CREATE TABLE c360_customer ({declarations})")
    names = [column["name"] for column in columns]
    rows = [_anchored_row(anchored), _product_only_row(product_only)]
    for row in rows:
        missing = [name for name in names if name not in row]
        extra = [name for name in row if name not in names]
        if missing or extra:
            raise RuntimeError(f"fixture row does not match the contract: missing={missing} extra={extra}")
        placeholders = ", ".join("?" for _ in names)
        con.execute(
            f"INSERT INTO c360_customer ({', '.join(names)}) VALUES ({placeholders})",
            [row[name] for name in names],
        )
    con.execute(
        f"COPY c360_customer TO '{_sql_path(destination / 'c360_customer.parquet')}' (FORMAT PARQUET)"
    )


def _base_row(golden: str, status: str) -> dict:
    """Null stops stay null. Counts that are known to be zero are zero."""
    row = {column["name"]: None for column in c360_columns()}
    row.update(
        {
            "golden_id": golden,
            "as_of_date": AS_OF_DATE,
            "release_id": RELEASE_ID,
            "identity_status": status,
            "source_systems": "",
            "link_methods": "",
            "link_evidence_classes": "",
            "time_zone_status": "unknown",
            "n_crm_records": 0,
            "n_source_keys": 0,
            "n_accounts": 0,
            "n_open_accounts": 0,
            "n_card": 0,
            "n_loan": 0,
            "n_deposit": 0,
            "n_accounts_dpd_unknown": 0,
            "n_joint_holder_roles": 0,
            "n_co_borrower_roles": 0,
            "has_open_case": False,
            "n_open_cases": 0,
            "n_cases_total": 0,
            "open_case_ids_truncated": False,
            "n_hour_repaired": 0,
            "n_sms_telemetry_conflict": 0,
            "n_open_ptp": 0,
            "open_ptp_ids_truncated": False,
            "ptp_kept_12m": 0,
            "ptp_partially_kept_12m": 0,
            "ptp_broken_12m": 0,
            "n_active_plans": 0,
            "active_plan_ids_truncated": False,
            "bureau_status": "missing",
            "income_status": "unknown",
            "dq_flags_truncated": False,
            "n_quarantined_events": 0,
            "n_review_events": 0,
            "lineage_ref": "lineage",
            "contact_constraint_ref": "contact_constraint",
            "identity_rule_version": IDENTITY_RULE_VERSION,
            "context_version": "metric-v4.0",
        }
    )
    for metric in ("past_due", "balance_owed", "deposits_held", "overdraft_drawn"):
        for currency in ("cad", "usd"):
            prefix = f"{metric}_{currency}"
            row[f"{prefix}_eligible_count"] = 0
            row[f"{prefix}_known_count"] = 0
            row[f"{prefix}_unknown_count"] = 0
            row[f"{prefix}_coverage_status"] = "unknown"
    return row


def _anchored_row(golden: str) -> dict:
    row = _base_row(golden, "crm_anchored")
    row.update(
        {
            "n_crm_records": 1,
            "n_source_keys": 2,
            "source_systems": "CRM|CARDS",
            "link_methods": "crm_anchor|account_bridge",
            "link_evidence_classes": "deterministic_agreement",
            "legal_name": "FIXTURE PERSON",
            "date_of_birth": "1990-02-07",
            "province_code": "QC",
            "preferred_language": "fr",
            "cease_contact": False,
            "deceased": False,
            "bankruptcy": False,
            "consumer_proposal": False,
            "national_dncl_telemarketing_only": True,
            "n_accounts": 1,
            "n_open_accounts": 1,
            "n_card": 1,
            "max_dpd_primary_all": 10,
            "max_dpd_primary_open": 10,
            "past_due_cad": "150.00",
            "balance_owed_cad": "1000.00",
            "past_due_cad_eligible_count": 1,
            "past_due_cad_known_count": 1,
            "past_due_cad_coverage_status": "complete",
            "balance_owed_cad_eligible_count": 1,
            "balance_owed_cad_known_count": 1,
            "balance_owed_cad_coverage_status": "complete",
            "has_open_case": True,
            "n_open_cases": 1,
            "n_cases_total": 1,
            "open_case_ids_top20": "CS-FIXTURE-1",
            "worst_open_case_id": "CS-FIXTURE-1",
            "worst_open_case_dpd": 10,
            "worst_open_bucket_stored": "1-30",
            "worst_open_bucket_recomputed": "1-30",
            "open_case_overdue_cad": "80.00",
            "attempts_7d": 1,
            "attempts_30d": 1,
            "rpc_30d": 0,
            "n_open_ptp": 1,
            "open_ptp_ids_top20": "PTP-FIXTURE-1",
        }
    )
    return row


def _product_only_row(golden: str) -> dict:
    row = _base_row(golden, "product_only")
    row.update(
        {
            "n_source_keys": 1,
            "source_systems": "CARDS",
            "link_methods": "product_only",
            "link_evidence_classes": "product_only",
        }
    )
    return row


def _write_supporting(con: duckdb.DuckDBPyConnection, destination: Path, anchored: str, product_only: str) -> None:
    samples = {
        "identity_map": [
            {
                "source_system": "CRM",
                "source_key": "MAB-FIXTURE-1",
                "golden_id": anchored,
                "method": "crm_anchor",
                "confidence_kind": "deterministic_agreement",
                "fields_agreed": "crm_customer_id",
                "rule_version": IDENTITY_RULE_VERSION,
                "decision_version": "decision-v4.0",
                "observation_time_status": "current_reconstruction",
                "release_id": RELEASE_ID,
            },
            {
                "source_system": "CARDS",
                "source_key": "CXFIXTURE1",
                "golden_id": anchored,
                "method": "account_bridge",
                "confidence_kind": "deterministic_agreement",
                "fields_agreed": "account_id",
                "rule_version": IDENTITY_RULE_VERSION,
                "decision_version": "decision-v4.0",
                "observation_time_status": "current_reconstruction",
                "release_id": RELEASE_ID,
            },
            {
                "source_system": "CARDS",
                "source_key": "CXFIXTURE2",
                "golden_id": product_only,
                "method": "product_only",
                "confidence_kind": "product_only",
                "rule_version": IDENTITY_RULE_VERSION,
                "decision_version": "decision-v4.0",
                "observation_time_status": "current_reconstruction",
                "release_id": RELEASE_ID,
            },
        ],
        "golden_person": [
            {
                "golden_id": anchored,
                "identity_status": "crm_anchored",
                "legal_name": "FIXTURE PERSON",
                "date_of_birth": "1990-02-07",
                "province_code": "QC",
                "as_of_date": AS_OF_DATE,
                "identity_rule_version": IDENTITY_RULE_VERSION,
                "release_id": RELEASE_ID,
            },
            {
                "golden_id": product_only,
                "identity_status": "product_only",
                "as_of_date": AS_OF_DATE,
                "identity_rule_version": IDENTITY_RULE_VERSION,
                "release_id": RELEASE_ID,
            },
        ],
        "account_registry": [
            {
                "account_key": "C-FIXTURE-1",
                "family": "card",
                "source_system": "CARDS",
                "currency": "CAD",
                "is_open": True,
                "dpd": 10,
                "dpd_applicable": True,
                "past_due": "150.00",
                "balance_owed": "1000.00",
                "release_id": RELEASE_ID,
            }
        ],
        "person_account_role": [
            {
                "golden_id": anchored,
                "account_key": "C-FIXTURE-1",
                "role": "primary",
                "evidence_date": AS_OF_DATE,
                "interval_status": "current_only",
                "release_id": RELEASE_ID,
            }
        ],
        "account_person_observation": [
            {
                "account_key": "C-FIXTURE-1",
                "evidence_date": AS_OF_DATE,
                "crm_customer_id": "MAB-FIXTURE-1",
                "source": "account_monthly_snapshot",
                "evidence_precision": "snapshot_date",
                "release_id": RELEASE_ID,
            }
        ],
        "case_registry": [
            {
                "case_id": "CS-FIXTURE-1",
                "golden_id": anchored,
                "outcome": "",
                "overdue_cad": "80.00",
                "dpd": 10,
                "bucket_stored": "1-30",
                "release_id": RELEASE_ID,
            }
        ],
        "case_account": [
            {"case_id": "CS-FIXTURE-1", "account_key": "C-FIXTURE-1", "release_id": RELEASE_ID}
        ],
        "id_repair": [
            {
                "raw_value": "KEH-8493",
                "repaired_value": "KEH-8490",
                "method": "snapshot_same_account_one_edit",
                "evidence": "same account, one character, unique partner",
                "rule_version": IDENTITY_RULE_VERSION,
                "release_id": RELEASE_ID,
            }
        ],
        "contact_event": [
            {
                "event_id": "CT-FIXTURE-1",
                "golden_id": anchored,
                "case_id": "CS-FIXTURE-1",
                "event_ts": "2026-09-20 18:00:00",
                "is_attempt": True,
                "is_rpc": False,
                "is_system": False,
                "channel_clean": "phone",
                "contact_hour_from_ts": 18,
                "hour_disagreement": False,
                "release_id": RELEASE_ID,
            }
        ],
        "promise_event": [
            {
                "promise_id": "PTP-FIXTURE-1",
                "golden_id": anchored,
                "case_id": "CS-FIXTURE-1",
                "status": "open",
                "created_date": "2026-09-15",
                "release_id": RELEASE_ID,
            }
        ],
    }
    for product in products():
        if product["name"] == "c360_customer":
            continue
        _write_table(con, destination, product["name"], samples.get(product["name"], []))


def _write_table(con: duckdb.DuckDBPyConnection, destination: Path, name: str, rows: list[dict]) -> None:
    columns = product_columns(name)
    declarations = ", ".join(f"{column['name']} {column['type']}" for column in columns)
    con.execute(f"CREATE TABLE {name} ({declarations})")
    names = [column["name"] for column in columns]
    if rows:
        slots = ", ".join("?" for _ in names)
        con.executemany(
            f"INSERT INTO {name} ({', '.join(names)}) VALUES ({slots})",
            [[row.get(name) for name in names] for row in rows],
        )
    con.execute(f"COPY {name} TO '{_sql_path(destination / f'{name}.parquet')}' (FORMAT PARQUET)")


def _manifest(destination: Path, catalog: dict) -> dict:
    listed = []
    for product in products():
        path = destination / f"{product['name']}.parquet"
        listed.append(
            {
                "name": product["name"],
                "path": path.name,
                "rows": _row_count(path),
                "grain": product["grain"],
                "keys": product["keys"],
                "batch": product["batch"],
                "schema": [
                    {"name": column["name"], "type": column["type"], "nullable": column["nullable"]}
                    for column in catalog[product["name"]]
                ],
            }
        )
    return {
        "manifest_schema_version": "layer1-release-v4",
        "release_id": RELEASE_ID,
        "run_id": RUN_ID,
        "status": "fixture",
        "as_of_date": AS_OF_DATE,
        "source": {"kind": "synthetic_fixture", "population": "two fictional people"},
        "versions": {"identity_rule_version": IDENTITY_RULE_VERSION, "context_version": "metric-v4.0"},
        "products": listed,
        "gate_A": False,
        "gate_B": {"historical_features_enabled": False, "certified_families": []},
        "capabilities": {"contact_scheduling_enabled": False, "historical_features_enabled": False},
        "limitations": [
            "Schema handoff only. Not the Maple population.",
            "History products in this directory are empty shells with the declared columns.",
            "out/CURRENT.json is unchanged.",
        ],
    }


def _require_schema(manifest: dict) -> None:
    schema = release_schema()
    missing = [key for key in schema["required"] if key not in manifest]
    if missing:
        raise RuntimeError(f"fixture manifest is missing {missing}")
    for product in manifest["products"]:
        if not product.get("schema"):
            raise RuntimeError(f"{product['name']} has no schema")


def _row_count(path: Path) -> int:
    con = duckdb.connect()
    try:
        return int(con.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0])
    finally:
        con.close()


def _sql_path(path: Path) -> str:
    return str(path).replace("\\", "/").replace("'", "''")


def main() -> None:
    print(write_fixture())


if __name__ == "__main__":
    main()
