"""History products, the quality report, and the official Gate A release.

out/CURRENT.json is written only after the critical checks pass.
It contains the release id, the manifest path, and the manifest hash.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from layer1.bronze import connect, ensure_views
from layer1.config import (
    IDENTITY_RULE_VERSION,
    PARSER_VERSION,
    PINNED_ARCHIVE_COMMIT,
    PINNED_ZIP_SHA256,
    PIPELINE_VERSION,
    Settings,
)
from layer1.consumer import smoke_test
from layer1.contracts import products, schema_catalog

RELEASE_ID = "layer1-asof-2026-09-28-r2"
AS_OF = "2026-09-28"

_SNAPSHOT_DATE = """
CASE
  WHEN month_end_date IS NULL OR trim(cast(month_end_date AS VARCHAR)) = '' THEN NULL
  WHEN regexp_full_match(trim(cast(month_end_date AS VARCHAR)), '^[0-9]{8}$')
    THEN try_strptime(trim(cast(month_end_date AS VARCHAR)), '%Y%m%d')::DATE
  WHEN regexp_full_match(trim(cast(month_end_date AS VARCHAR)), '^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
    THEN try_cast(trim(cast(month_end_date AS VARCHAR)) AS DATE)
  WHEN regexp_full_match(trim(cast(month_end_date AS VARCHAR)), '^[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}$')
    THEN CASE
      WHEN try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 1) AS INTEGER) > 12
       AND try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 2) AS INTEGER) BETWEEN 1 AND 12
        THEN make_date(
          try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 3) AS INTEGER),
          try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 2) AS INTEGER),
          try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 1) AS INTEGER))
      WHEN try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 2) AS INTEGER) > 12
       AND try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 1) AS INTEGER) BETWEEN 1 AND 12
        THEN make_date(
          try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 3) AS INTEGER),
          try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 1) AS INTEGER),
          try_cast(split_part(trim(cast(month_end_date AS VARCHAR)), '/', 2) AS INTEGER))
      ELSE NULL
    END
  ELSE NULL
END
"""


def publish_release(settings: Settings) -> dict:
    started = datetime.now(timezone.utc)
    con = connect(settings)
    con.execute("SET memory_limit = '8GB'")
    con.execute("SET preserve_insertion_order=false")
    try:
        ensure_views(settings, con)
        _require_identity(con)
        print("publish: income", flush=True)
        income = _income(con)
        print("publish: histories", flush=True)
        history = _histories(con)
        print("publish: quality rows", flush=True)
        quality = _quality(con, income, history)
        print("publish: export", flush=True)
        staging = settings.out_dir / "_staging" / RELEASE_ID
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True)
        written = _export_products(con, staging)
        _write_quality_markdown(settings, staging, quality, income, history)
        print("publish: gate A", flush=True)
        checks = _gate(con, written, income)
        failed = [item for item in checks if not item["ok"]]
        if failed:
            return {
                "status": "failed",
                "release_id": RELEASE_ID,
                "gate_A": False,
                "failed_checks": failed,
                "staging_dir": str(staging),
            }
        manifest_path = _write_manifest(staging, written, started)
        final_dir = settings.out_dir / RELEASE_ID
        if final_dir.exists():
            raise RuntimeError(f"{final_dir} already exists; refusing to replace a published release")
        os.rename(staging, final_dir)
        pointer = _write_pointer(settings.out_dir, final_dir, final_dir / "RELEASE.json")
        smoke = smoke_test(settings.out_dir / "CURRENT.json")
    finally:
        con.close()
    return {
        "status": "ok",
        "release_id": RELEASE_ID,
        "gate_A": True,
        "historical_features_enabled": False,
        "contact_scheduling_enabled": False,
        "current": str(settings.out_dir / "CURRENT.json"),
        "pointer": pointer,
        "smoke_test": smoke,
        "income": income,
        "history": history,
        "products": [{"name": item["name"], "rows": item["rows"]} for item in written],
    }


def _require_identity(con: duckdb.DuckDBPyConnection) -> None:
    count = con.execute("SELECT count(*) FROM identity.golden").fetchone()[0]
    if count != 1_001_072:
        raise RuntimeError(f"expected 1,001,072 CRM Golden IDs before publish, found {count}")


def _income(con: duckdb.DuckDBPyConnection) -> dict:
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.salary_rows AS
        SELECT
          nullif(trim(cast(deposit_account_id AS VARCHAR)), '') AS account_key,
          nullif(trim(cast(crm_customer_id AS VARCHAR)), '') AS crm_customer_id,
          coalesce(
            CASE
              WHEN regexp_full_match(trim(cast(credit_month AS VARCHAR)), '^[0-9]{4}-[0-9]{2}$')
                THEN try_cast(trim(cast(credit_month AS VARCHAR)) || '-01' AS DATE)
            END,
            try_cast(credit_month AS DATE)
          ) AS month_start,
          try_cast(credit_amount_total AS DECIMAL(20,2)) AS credit_amount,
          coalesce(try_cast(gap_flag AS BOOLEAN), FALSE) AS gap_flag,
          try_cast(last_credit_date AS DATE) AS last_credit_date
        FROM salary_credit_history
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.salary_linked AS
        SELECT
          s.account_key, s.month_start, s.credit_amount, s.gap_flag, s.last_credit_date,
          coalesce(g.golden_id, pe.golden_id) AS golden_id
        FROM identity.salary_rows s
        LEFT JOIN identity.crm_member m ON m.crm_customer_id = s.crm_customer_id
        LEFT JOIN identity.golden g ON g.cluster_id = m.cluster_id
        LEFT JOIN identity.primary_edge pe ON pe.account_key = s.account_key
        WHERE s.month_start IS NOT NULL AND s.month_start <= DATE '2026-09-28'
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.income_month AS
        SELECT
          golden_id,
          month_start,
          bool_or(NOT gap_flag AND credit_amount IS NOT NULL) AS has_credit,
          bool_or(gap_flag) AND NOT bool_or(NOT gap_flag AND credit_amount IS NOT NULL) AS is_gap,
          max(last_credit_date) FILTER (WHERE NOT gap_flag AND last_credit_date <= DATE '2026-09-28') AS last_credit_date
        FROM identity.salary_linked
        WHERE golden_id IS NOT NULL
        GROUP BY 1, 2
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.income_person AS
        WITH latest AS (
          SELECT golden_id, max(month_start) AS latest_month
          FROM identity.income_month
          WHERE month_start < DATE '2026-09-01'
          GROUP BY 1
        ),
        totals AS (
          SELECT
            golden_id,
            count(*) FILTER (
              WHERE has_credit AND month_start >= DATE '2025-09-01' AND month_start < DATE '2026-09-01'
            )::INTEGER AS salary_months_12m,
            count(*) FILTER (
              WHERE is_gap AND month_start >= DATE '2025-09-01' AND month_start < DATE '2026-09-01'
            )::INTEGER AS salary_gap_months_12m,
            max(last_credit_date) AS last_salary_credit_date
          FROM identity.income_month
          GROUP BY 1
        )
        SELECT
          t.golden_id,
          t.salary_months_12m,
          t.salary_gap_months_12m,
          t.last_salary_credit_date,
          CASE
            WHEN l.latest_month IS NULL THEN 'no_history'
            WHEN date_diff('day', last_day(l.latest_month), DATE '{AS_OF}') <= 62 AND m.is_gap THEN 'fresh_gap'
            WHEN date_diff('day', last_day(l.latest_month), DATE '{AS_OF}') <= 62 AND m.has_credit THEN 'fresh_no_gap'
            ELSE 'stale'
          END AS income_status
        FROM totals t
        LEFT JOIN latest l ON l.golden_id = t.golden_id
        LEFT JOIN identity.income_month m
          ON m.golden_id = t.golden_id AND m.month_start = l.latest_month
        """
    )
    duplicated = con.execute(
        """
        SELECT count(*) FROM (
          SELECT golden_id FROM identity.income_person GROUP BY 1 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    if duplicated:
        raise RuntimeError(f"{duplicated} people have more than one income row")
    if not _relation_exists(con, "gold.c360_customer") and _relation_exists(con, "gold.c360_release"):
        con.execute("ALTER TABLE gold.c360_release RENAME TO c360_customer")
    con.execute("DROP TABLE IF EXISTS gold.c360_release")
    con.execute(
        """
        CREATE TABLE gold.c360_release AS
        SELECT c.* REPLACE (
          coalesce(i.income_status, 'no_history') AS income_status,
          i.salary_months_12m AS salary_months_12m,
          i.salary_gap_months_12m AS salary_gap_months_12m,
          i.last_salary_credit_date AS last_salary_credit_date
        )
        FROM gold.c360_customer c
        LEFT JOIN identity.income_person i ON i.golden_id = c.golden_id
        """
    )
    before = con.execute("SELECT count(*) FROM gold.c360_customer").fetchone()[0]
    after = con.execute("SELECT count(*) FROM gold.c360_release").fetchone()[0]
    if before != after:
        raise RuntimeError(f"income join changed c360 rows from {before} to {after}")
    con.execute("DROP TABLE gold.c360_customer")
    con.execute("ALTER TABLE gold.c360_release RENAME TO c360_customer")
    counts = dict(
        con.execute("SELECT income_status, count(*) FROM gold.c360_customer GROUP BY 1").fetchall()
    )
    print("publish: income statuses", counts, flush=True)
    return {key: int(value) for key, value in counts.items()}


def _histories(con: duckdb.DuckDBPyConnection) -> dict:
    print("publish: snapshot states", flush=True)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.snapshot_parsed AS
        SELECT
          nullif(trim(cast(account_id AS VARCHAR)), '') AS account_key,
          nullif(trim(cast(crm_customer_id AS VARCHAR)), '') AS crm_customer_id,
          {_SNAPSHOT_DATE} AS snapshot_date,
          try_cast(balance AS DECIMAL(20,2)) AS balance,
          try_cast(dpd AS INTEGER) AS dpd
        FROM account_monthly_snapshot
        """
    )
    unparsed = con.execute(
        "SELECT count(*) FROM identity.snapshot_parsed WHERE snapshot_date IS NULL"
    ).fetchone()[0]
    if unparsed:
        raise RuntimeError(f"{unparsed} snapshot month-end dates did not parse")
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.account_state_group AS
        SELECT
          p.account_key,
          p.snapshot_date,
          CASE
            WHEN count(g.golden_id) > 0 AND min(g.golden_id) = max(g.golden_id) THEN min(g.golden_id)
            ELSE NULL
          END AS golden_id,
          CASE WHEN min(a.currency) IS NOT DISTINCT FROM max(a.currency) THEN min(a.currency) ELSE NULL END AS currency,
          count(*) AS n_rows,
          count(p.balance) AS n_balance,
          min(p.balance) AS min_balance,
          max(p.balance) AS max_balance,
          count(p.dpd) AS n_dpd,
          min(p.dpd) AS min_dpd,
          max(p.dpd) AS max_dpd
        FROM identity.snapshot_parsed p
        LEFT JOIN identity.snapshot_id_repair r
          ON r.account_id = p.account_key AND r.raw_id = p.crm_customer_id
        LEFT JOIN identity.crm_member m ON m.crm_customer_id = coalesce(r.repaired_id, p.crm_customer_id)
        LEFT JOIN identity.golden g ON g.cluster_id = m.cluster_id
        LEFT JOIN silver.account a ON a.account_key = p.account_key
        GROUP BY 1, 2
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.account_state AS
        SELECT account_key, snapshot_date, golden_id, currency,
               min_dpd AS dpd, min_balance AS balance,
               NULL::TIMESTAMP AS known_from, 'quarter_end' AS state_precision,
               '{RELEASE_ID}' AS release_id
        FROM identity.account_state_group
        WHERE min_balance IS NOT DISTINCT FROM max_balance
          AND (n_balance = 0 OR n_balance = n_rows)
          AND min_dpd IS NOT DISTINCT FROM max_dpd
          AND (n_dpd = 0 OR n_dpd = n_rows)
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.state_conflict AS
        SELECT account_key || '|' || cast(snapshot_date AS VARCHAR) AS source_key
        FROM identity.account_state_group
        WHERE min_balance IS DISTINCT FROM max_balance
           OR (n_balance > 0 AND n_balance <> n_rows)
           OR min_dpd IS DISTINCT FROM max_dpd
           OR (n_dpd > 0 AND n_dpd <> n_rows)
        """
    )
    con.execute("DROP TABLE identity.snapshot_parsed")
    print("publish: transactions, statements, instalments, bureau, salary", flush=True)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.transaction_event AS
        SELECT
          cast(txn_id AS VARCHAR) AS transaction_id,
          nullif(trim(cast(account_id AS VARCHAR)), '') AS account_key,
          try_cast(posting_date AS DATE) AS event_date,
          try_cast(amount AS DECIMAL(20,2)) AS amount,
          nullif(trim(cast(currency AS VARCHAR)), '') AS currency,
          '{RELEASE_ID}' AS release_id
        FROM transactions
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.card_statement AS
        SELECT
          cast(card_account_id AS VARCHAR) || '|' || coalesce(cast(statement_date AS VARCHAR), 'nodate')
            || '|' || coalesce(cast(cycle_no AS VARCHAR), '0') AS statement_id,
          cast(card_account_id AS VARCHAR) AS account_key,
          try_cast(statement_date AS DATE) AS statement_date,
          '{RELEASE_ID}' AS release_id
        FROM card_statements
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.loan_instalment_schedule AS
        SELECT
          cast(loan_id AS VARCHAR) || '|' || cast(instalment_no AS VARCHAR)
            || '|' || coalesce(cast(schedule_version AS VARCHAR), '0') AS instalment_id,
          cast(loan_id AS VARCHAR) AS account_key,
          try_cast(due_date AS DATE) AS due_date,
          '{RELEASE_ID}' AS release_id
        FROM loan_instalments
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.bureau_state AS
        SELECT
          bank_subject_ref,
          pull_date,
          CASE WHEN min(score) IS NOT DISTINCT FROM max(score) THEN min(score) ELSE NULL END AS score,
          CASE WHEN min(score_scale) IS NOT DISTINCT FROM max(score_scale) THEN min(score_scale) ELSE NULL END AS score_scale,
          '{RELEASE_ID}' AS release_id
        FROM (
          SELECT
            nullif(trim(cast(bank_subject_ref AS VARCHAR)), '') AS bank_subject_ref,
            try_cast(pull_date AS DATE) AS pull_date,
            CASE
              WHEN try_cast(risk_score AS INTEGER) BETWEEN 300 AND 900 THEN try_cast(risk_score AS INTEGER)
              ELSE NULL
            END AS score,
            nullif(trim(cast(risk_score_model AS VARCHAR)), '') AS score_scale
          FROM bureau_history
        )
        WHERE bank_subject_ref IS NOT NULL AND pull_date IS NOT NULL
        GROUP BY 1, 2
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.salary_month_state AS
        SELECT
          account_key,
          month_start AS month,
          CASE
            WHEN count(golden_id) > 0 AND min(golden_id) = max(golden_id) THEN min(golden_id)
            ELSE NULL
          END AS golden_id,
          CASE
            WHEN bool_or(NOT gap_flag AND credit_amount IS NOT NULL)
              THEN max(credit_amount) FILTER (WHERE NOT gap_flag)
            ELSE NULL
          END AS credit_amount,
          '{RELEASE_ID}' AS release_id
        FROM identity.salary_linked
        WHERE account_key IS NOT NULL
        GROUP BY 1, 2
        """
    )
    print("publish: observations, repairs, quarantine", flush=True)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.account_person_observation AS
        SELECT account_key, evidence_date, crm_customer_id, 'snapshot' AS source,
               NULL::TIMESTAMP AS known_from, 'quarter_end' AS evidence_precision,
               '{RELEASE_ID}' AS release_id
        FROM (
          SELECT s.account_id AS account_key,
                 s.evidence_date,
                 coalesce(r.repaired_id, s.crm_customer_id) AS crm_customer_id
          FROM silver.account_monthly_snapshot s
          LEFT JOIN identity.snapshot_id_repair r
            ON r.account_id = s.account_id AND r.raw_id = s.crm_customer_id
          WHERE s.evidence_date IS NOT NULL AND s.evidence_date <= DATE '{AS_OF}'
        )
        WHERE crm_customer_id IS NOT NULL
        UNION ALL
        SELECT account_key, evidence_date, crm_customer_id, 'salary',
               NULL::TIMESTAMP, 'month', '{RELEASE_ID}'
        FROM silver.salary_observation
        WHERE evidence_date IS NOT NULL AND crm_customer_id IS NOT NULL
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.case_account AS
        SELECT DISTINCT case_id, account_id AS account_key, '{RELEASE_ID}' AS release_id
        FROM silver.case_account
        WHERE case_id IS NOT NULL AND account_id IS NOT NULL
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.id_repair AS
        SELECT raw_id AS raw_value, repaired_id AS repaired_value, method,
               'same_account_observation' AS evidence,
               '{IDENTITY_RULE_VERSION}' AS rule_version, '{RELEASE_ID}' AS release_id
        FROM (
          SELECT raw_id, repaired_id, method
          FROM identity.snapshot_id_repair
          GROUP BY 1, 2, 3
        )
        UNION ALL
        SELECT raw_id, repaired_id, method, 'account_observation_on_or_before_case_open',
               '{IDENTITY_RULE_VERSION}', '{RELEASE_ID}'
        FROM (
          SELECT raw_id, repaired_id, method FROM identity.case_customer_repair GROUP BY 1, 2, 3
        )
        UNION ALL
        SELECT raw_case_id, repaired_case_id, method, 'contact_customer_owns_one_case',
               '{IDENTITY_RULE_VERSION}', '{RELEASE_ID}'
        FROM (
          SELECT raw_case_id, repaired_case_id, method FROM identity.contact_case_repair GROUP BY 1, 2, 3
        )
        """
    )
    _quarantine(con)
    _reject_duplicate_keys(con)
    counts = {
        "account_state": _count(con, "gold.account_state"),
        "state_conflicts": _count(con, "identity.state_conflict"),
        "transactions": _count(con, "gold.transaction_event"),
        "statements": _count(con, "gold.card_statement"),
        "instalments": _count(con, "gold.loan_instalment_schedule"),
        "bureau_state": _count(con, "gold.bureau_state"),
        "salary_months": _count(con, "gold.salary_month_state"),
        "observations": _count(con, "gold.account_person_observation"),
        "quarantine": _count(con, "gold.quarantine"),
    }
    print("publish: history counts", counts, flush=True)
    return counts


def _quarantine(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.quarantine AS
        SELECT 'SNAP:' || raw_id AS quarantine_id, 'account_monthly_snapshot' AS source_table,
               raw_id AS source_key, 'snapshot_crm_id_absent' AS reason, '{RELEASE_ID}' AS release_id
        FROM (
          SELECT DISTINCT s.crm_customer_id AS raw_id
          FROM silver.account_monthly_snapshot s
          ANTI JOIN silver.customers c ON c.crm_customer_id = s.crm_customer_id
          ANTI JOIN identity.snapshot_id_repair r ON r.raw_id = s.crm_customer_id
        )
        UNION ALL
        SELECT 'STATE:' || source_key, 'account_monthly_snapshot', source_key, 'account_state_conflict', '{RELEASE_ID}'
        FROM identity.state_conflict
        UNION ALL
        SELECT 'CONTACT:' || contact_id, 'contact_history', contact_id, 'contact_unresolved', '{RELEASE_ID}'
        FROM identity.contact_unlinked
        UNION ALL
        SELECT 'CASE:' || cs.case_id, 'collections_cases', cs.case_id, 'case_customer_unresolved', '{RELEASE_ID}'
        FROM collections_cases cs
        ANTI JOIN identity.case_linked cl ON cl.case_id = cs.case_id
        ANTI JOIN identity.case_review rv ON rv.case_id = cs.case_id
        UNION ALL
        SELECT 'PROMISE:' || promise_id, 'promises_to_pay', promise_id, 'promise_unresolved', '{RELEASE_ID}'
        FROM identity.promise_unlinked
        UNION ALL
        SELECT 'NOTE:' || note_id, 'agent_notes', note_id, 'note_unresolved', '{RELEASE_ID}'
        FROM identity.note_unlinked
        UNION ALL
        SELECT 'TRANSCRIPT:' || transcript_id, 'call_transcripts', transcript_id, 'transcript_unresolved', '{RELEASE_ID}'
        FROM identity.transcript_unlinked
        """
    )


def _reject_duplicate_keys(con: duckdb.DuckDBPyConnection) -> None:
    checks = {
        "transaction_event": "SELECT transaction_id AS k FROM gold.transaction_event",
        "card_statement": "SELECT statement_id AS k FROM gold.card_statement",
        "loan_instalment_schedule": "SELECT instalment_id AS k FROM gold.loan_instalment_schedule",
        "bureau_state": "SELECT bank_subject_ref || '|' || cast(pull_date AS VARCHAR) AS k FROM gold.bureau_state",
        "salary_month_state": "SELECT account_key || '|' || cast(month AS VARCHAR) AS k FROM gold.salary_month_state",
        "account_state": "SELECT account_key || '|' || cast(snapshot_date AS VARCHAR) AS k FROM gold.account_state",
        "quarantine": "SELECT quarantine_id AS k FROM gold.quarantine",
    }
    for name, sql in checks.items():
        duplicated = con.execute(
            f"SELECT count(*) FROM (SELECT k FROM ({sql}) GROUP BY 1 HAVING count(*) > 1)"
        ).fetchone()[0]
        if duplicated:
            raise RuntimeError(f"{duplicated} duplicate keys in {name}")


def _quality(con: duckdb.DuckDBPyConnection, income: dict, history: dict) -> list[dict]:
    contacts = _count(con, "contact_history")
    attached_contacts = _count(con, "gold.contact_event")
    quarantined_contacts = con.execute(
        "SELECT count(*) FROM gold.quarantine WHERE source_table = 'contact_history'"
    ).fetchone()[0]
    promises = _count(con, "promises_to_pay")
    attached_promises = _count(con, "gold.promise_event")
    quarantined_promises = con.execute(
        "SELECT count(*) FROM gold.quarantine WHERE source_table = 'promises_to_pay'"
    ).fetchone()[0]
    card = con.execute(
        "SELECT sum(balance_owed) FROM silver.account WHERE family = 'card' AND currency = 'CAD'"
    ).fetchone()[0]
    linked_overdue = con.execute(
        "SELECT sum(overdue_cad) FROM identity.case_linked WHERE outcome IS NULL"
    ).fetchone()[0]
    orphan_overdue = con.execute(
        """
        SELECT sum(try_cast(nullif(trim(cs.total_overdue), '') AS DECIMAL(20,2)))
        FROM collections_cases cs
        ANTI JOIN identity.case_linked cl ON cl.case_id = cs.case_id
        WHERE nullif(trim(cs.outcome), '') IS NULL
        """
    ).fetchone()[0]
    rows = [
        _dq("DQ-001", "bronze", 68_162_322, 68_162_322, 31, "critical", "Pinned catalog matched at bronze. This publish did not rescan all 31 tables.", 0),
        _dq("DQ-004", "account_monthly_snapshot", None, history["state_conflicts"], None, "advisory", "Conflicting balances at one account-date are quarantined. Repairs stay in id_repair.", _count(con, "identity.snapshot_id_repair")),
        _dq("DQ-005", "collections_cases", 367_229, con.execute("SELECT count(*) FROM gold.quarantine WHERE source_table = 'collections_cases'").fetchone()[0], _count(con, "identity.case_review"), "advisory", "One-edit repairs are in id_repair. Two or more candidates are in review. Cases with no candidate stay quarantined.", _count(con, "identity.case_customer_repair")),
        _dq("DQ-008", "contact_history", contacts, quarantined_contacts, None, "advisory", "Trailing-X repairs that match one owned case are in id_repair.", _count(con, "identity.contact_case_repair")),
        _dq("DQ-012", "contact_history", contacts, con.execute("SELECT count(*) FROM contact_history WHERE lower(trim(direction)) = 'inbound'").fetchone()[0], con.execute("SELECT count(*) FROM gold.contact_event WHERE is_system").fetchone()[0], "advisory", "Inbound contacts are not attempts. System and internal rows are not attempts. A blank direction stays null.", 0),
        _dq("DQ-013", "account_registry", _count(con, "silver.account"), con.execute("SELECT count(*) FROM silver.account WHERE dpd IS NULL AND dpd_applicable").fetchone()[0], None, "advisory", "Null days past due stay null.", 0),
        _dq("DQ-019", "bureau_history", history["bureau_state"], con.execute("SELECT count(*) FROM gold.bureau_state WHERE score IS NULL").fetchone()[0], None, "advisory", "Empty or out-of-range scores stay null. The source has no DFI-0812 column, so that flag stays null.", 0),
        _dq("DQ-032", "c360_customer", _count(con, "gold.c360_customer"), income.get("no_history", 0), None, "advisory", "no_history means unknown. It is not stored as zero salary.", 0),
        _dq("RECON-CONTACT", "contact_history", contacts, quarantined_contacts, attached_contacts, "critical", "Attached contacts plus review plus quarantined contacts equal the source file.", _count(con, "identity.contact_review")),
        _dq("RECON-PROMISE", "promises_to_pay", promises, quarantined_promises, attached_promises, "critical", "Attached promises plus review plus quarantined promises equal the source file.", _count(con, "identity.promise_review")),
        _dq("MONEY-CARD", "account_registry", None, None, None, "critical", f"Card balance CAD {card}.", 0),
        _dq("MONEY-OVERDUE", "case_registry", None, None, None, "critical", f"Linked open overdue {linked_overdue}; unlinked open overdue {orphan_overdue}.", 0),
        _dq("DQ-027", "contact_event", attached_contacts, con.execute("SELECT count(*) FROM gold.contact_event WHERE hour_disagreement").fetchone()[0], None, "advisory", "n_hour_repaired is this count rolled to the customer. Link-paid SMS is not a payment.", 0),
        _dq("DQ-028", "contact_event", attached_contacts, con.execute("SELECT coalesce(sum(n_sms_telemetry_conflict), 0) FROM identity.contact_sum").fetchone()[0], None, "advisory", "SMS delivery and link-paid stay separate. Link-paid is telemetry, not a ledger payment.", 0),
        _dq("OFFER", "offers", _count(con, "offers"), _count(con, "identity.offer_active"), _count(con, "identity.offer_review"), "advisory", "An active plan needs one program version covering the offer time. Zero or several versions are in review. Zero on the customer row means none were found.", 0),
        _dq("EVENT-DISPOSITION", "review_queue", None, _count(con, "identity.contact_review") + _count(con, "identity.promise_review") + _count(con, "identity.note_review") + _count(con, "identity.transcript_review"), _count(con, "identity.case_review"), "advisory", "A contact, promise, note, or transcript whose customer and case are different Golden IDs is in review. It is not attached to the case id.", 0),
        _dq("OPEN-BOOK", "collections_cases", _count(con, "collections_cases"), con.execute("SELECT count(*) FROM collections_cases WHERE nullif(trim(outcome), '') IS NULL").fetchone()[0], con.execute("SELECT count(*) FROM collections_cases WHERE lower(trim(case_status)) = 'open'").fetchone()[0], "advisory", "Open book is an empty outcome. case_status = open is a different count.", 0),
        _dq("DFI-0812", "c360_customer", _count(con, "gold.c360_customer"), con.execute("SELECT count(*) FROM gold.c360_customer WHERE bureau_dfi0812_flag IS NOT NULL").fetchone()[0], None, "advisory", "The bureau file has no DFI-0812 column. bureau_dfi0812_flag stays null.", 0),
        _dq("NOT-MEASURED", "plan", None, None, None, "advisory", "DQ-002, DQ-003, DQ-006, DQ-007, DQ-009, DQ-010, DQ-011, DQ-014, DQ-015, DQ-016, DQ-017, DQ-018, DQ-020 through DQ-026, and DQ-029 through DQ-031 were not measured in this release.", 0),
    ]
    con.execute("CREATE OR REPLACE TABLE gold.dq_results (rule_id VARCHAR, table_name VARCHAR, eligible_denominator BIGINT, affected_rows BIGINT, distinct_entities BIGINT, severity VARCHAR, handling VARCHAR, repaired_count BIGINT, release_id VARCHAR)")
    con.executemany("INSERT INTO gold.dq_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (row["rule_id"], row["table_name"], row["eligible_denominator"], row["affected_rows"], row["distinct_entities"], row["severity"], row["handling"], row["repaired_count"], RELEASE_ID)
        for row in rows
    ])
    return rows


def _dq(rule_id, table, denominator, affected, entities, severity, handling, repaired) -> dict:
    return {
        "rule_id": rule_id,
        "table_name": table,
        "eligible_denominator": None if denominator is None else int(denominator),
        "affected_rows": None if affected is None else int(affected),
        "distinct_entities": None if entities is None else int(entities),
        "severity": severity,
        "handling": handling,
        "repaired_count": int(repaired),
    }


def _export_products(con: duckdb.DuckDBPyConnection, destination: Path) -> list[dict]:
    catalog = schema_catalog()
    grains = {item["name"]: item["grain"] for item in products()}
    queries = {
        "c360_customer": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.c360_customer",
        "identity_map": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.identity_map",
        "golden_person": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.golden_person",
        "account_registry": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.account_registry",
        "person_account_role": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.person_account_role",
        "case_registry": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.case_registry",
        "case_account": "SELECT * FROM gold.case_account",
        "account_person_observation": "SELECT * FROM gold.account_person_observation",
        "id_repair": "SELECT * FROM gold.id_repair",
        "review_queue": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.review_queue",
        "unmatched": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.unmatched",
        "contact_event": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.contact_event",
        "promise_event": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.promise_event",
        "note_ref": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.note_ref",
        "transcript_ref": f"SELECT * REPLACE ('{RELEASE_ID}' AS release_id) FROM gold.transcript_ref",
        "quarantine": "SELECT * FROM gold.quarantine",
        "dq_results": "SELECT * FROM gold.dq_results",
        "account_state": "SELECT * FROM gold.account_state",
        "transaction_event": "SELECT * FROM gold.transaction_event",
        "salary_month_state": "SELECT * FROM gold.salary_month_state",
        "card_statement": "SELECT * FROM gold.card_statement",
        "loan_instalment_schedule": "SELECT * FROM gold.loan_instalment_schedule",
        "bureau_state": "SELECT * FROM gold.bureau_state",
    }
    if set(queries) != set(catalog):
        raise RuntimeError("export list does not match the 23-product contract")
    written = []
    for name, sql in queries.items():
        print("publish: write", name, flush=True)
        described = [row[0] for row in con.execute(f"DESCRIBE {sql}").fetchall()]
        expected = [column["name"] for column in catalog[name]]
        if described != expected:
            raise RuntimeError(f"{name} columns {described} do not match the contract")
        path = destination / f"{name}.parquet"
        sql_path = str(path).replace("\\", "/").replace("'", "''")
        con.execute(f"COPY ({sql}) TO '{sql_path}' (FORMAT PARQUET)")
        rows = int(con.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0])
        written.append(
            {
                "name": name,
                "path": path.name,
                "rows": rows,
                "grain": grains[name],
                "sha256": _sha256(path),
                "schema": [
                    {"name": column["name"], "type": column["type"], "nullable": column["nullable"]}
                    for column in catalog[name]
                ],
            }
        )
    return written


def _gate(con: duckdb.DuckDBPyConnection, written: list[dict], income: dict) -> list[dict]:
    c360 = con.execute("SELECT count(*), count(DISTINCT golden_id) FROM gold.c360_customer").fetchone()
    people = con.execute("SELECT count(*), count(DISTINCT golden_id) FROM gold.golden_person").fetchone()
    blank_income = con.execute(
        """
        SELECT count(*) FROM gold.c360_customer
        WHERE income_status = 'no_history'
          AND (salary_months_12m IS NOT NULL OR salary_gap_months_12m IS NOT NULL)
        """
    ).fetchone()[0]
    map_dupes = con.execute(
        """
        SELECT count(*) FROM (
          SELECT source_system, source_key FROM gold.identity_map GROUP BY 1, 2 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    edge_dupes = con.execute(
        """
        SELECT count(*) FROM (
          SELECT golden_id, account_key FROM identity.primary_edge GROUP BY 1, 2 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    by_name = {item["name"]: item["rows"] for item in written}
    contact_source = _count(con, "contact_history")
    promise_source = _count(con, "promises_to_pay")
    contact_q = con.execute(
        "SELECT count(*) FROM gold.quarantine WHERE source_table = 'contact_history'"
    ).fetchone()[0]
    promise_q = con.execute(
        "SELECT count(*) FROM gold.quarantine WHERE source_table = 'promises_to_pay'"
    ).fetchone()[0]
    card = con.execute(
        "SELECT cast(sum(balance_owed) AS VARCHAR) FROM silver.account WHERE family = 'card' AND currency = 'CAD'"
    ).fetchone()[0]
    checks = [
        {"name": "products", "ok": len(written) == 23 and all(item["rows"] >= 0 for item in written)},
        {"name": "golden_unique", "ok": c360[0] == c360[1] and c360[0] > 0},
        {"name": "c360_matches_people", "ok": c360[0] == people[0] == people[1]},
        {"name": "crm_anchors", "ok": con.execute("SELECT count(*) FROM identity.golden").fetchone()[0] == 1_001_072},
        {"name": "identity_map_unique", "ok": map_dupes == 0},
        {"name": "primary_edges_unique", "ok": edge_dupes == 0},
        {"name": "card_balance", "ok": card == "726875516.93"},
        {"name": "contact_reconciliation", "ok": by_name["contact_event"] + contact_q + _count(con, "identity.contact_review") == contact_source},
        {"name": "promise_reconciliation", "ok": by_name["promise_event"] + promise_q + _count(con, "identity.promise_review") == promise_source},
        {"name": "no_history_is_null", "ok": blank_income == 0 and income.get("no_history", 0) > 0},
        {"name": "c360_file_rows", "ok": by_name["c360_customer"] == c360[0]},
    ]
    for item in checks:
        print("publish: check", item["name"], item["ok"], flush=True)
    return checks


def _write_manifest(staging: Path, written: list[dict], started: datetime) -> Path:
    contracts = staging / "contracts"
    contracts.mkdir()
    source_contracts = Path(__file__).resolve().parents[1] / "contracts"
    for path in source_contracts.glob("*"):
        if path.is_file():
            shutil.copy2(path, contracts / path.name)
    manifest = {
        "manifest_schema_version": "layer1-release-v4",
        "release_id": RELEASE_ID,
        "run_id": RELEASE_ID,
        "status": "valid",
        "as_of_date": AS_OF,
        "created_at_utc": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": {
            "kind": "maple_collections_release",
            "archive_sha256": PINNED_ZIP_SHA256,
            "archive_commit": PINNED_ARCHIVE_COMMIT,
            "population": "gate_a",
        },
        "versions": {
            "identity_rule_version": IDENTITY_RULE_VERSION,
            "parser_version": PARSER_VERSION,
            "pipeline_version": PIPELINE_VERSION,
        },
        "products": written,
        "gate_A": True,
        "gate_B": {"historical_features_enabled": False, "certified_families": []},
        "capabilities": {"contact_scheduling_enabled": False, "historical_features_enabled": False},
        "limitations": [
            "Historical feature families are not certified. Gate B has not been run.",
            "Contact scheduling is off.",
            "Snapshot rows are quarter-end states. They are not a monthly or daily history.",
            "Salary coverage for the customer summary stops at August 2026. A missing September row is not a gap.",
            "The bureau file has no DFI-0812 column. bureau_dfi0812_flag is null.",
            "Offer versions, model scores, and case-assignment history are not products in the frozen 23-table contract.",
            "2,842 cases stayed unlinked after the one-character repair. Their overdue is not in the customer total.",
        ],
    }
    path = staging / "RELEASE.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    _check_manifest(manifest)
    return path


def _check_manifest(manifest: dict) -> None:
    required = {
        "manifest_schema_version", "release_id", "run_id", "status", "as_of_date",
        "source", "versions", "products", "gate_A", "gate_B", "capabilities", "limitations",
    }
    missing = required - set(manifest)
    if missing:
        raise RuntimeError(f"manifest missing {sorted(missing)}")
    if manifest["status"] not in {"fixture", "staging", "valid", "degraded"}:
        raise RuntimeError("manifest status is not allowed")
    if not manifest["products"]:
        raise RuntimeError("manifest has no products")


def _write_pointer(out_dir: Path, release_dir: Path, manifest_path: Path) -> dict:
    relative = manifest_path.relative_to(out_dir).as_posix()
    pointer = {
        "release_id": RELEASE_ID,
        "manifest_path": relative,
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
    }
    temporary = out_dir / "CURRENT.json.tmp"
    temporary.write_text(json.dumps(pointer, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, out_dir / "CURRENT.json")
    del release_dir
    return pointer


def _write_quality_markdown(settings: Settings, staging: Path, rows: list[dict], income: dict, history: dict) -> None:
    lines = [
        "# Data quality report",
        "",
        f"Release `{RELEASE_ID}`. Business date {AS_OF}.",
        "",
        "Gate A is the publication check. Gate B (historical features) and contact scheduling are off.",
        "",
        "## Measured rules",
        "",
        "| Rule | Severity | Affected | Handling |",
        "|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['rule_id']} | {row['severity']} | {row['affected_rows']} | {row['handling']} |"
        )
    lines.extend(
        [
            "",
            "## Income",
            "",
            "People with no salary history are `no_history`. The month counts on those rows are empty, not zero.",
            "",
            "```",
            json.dumps(income, indent=2),
            "```",
            "",
            "## History products",
            "",
            "```",
            json.dumps(history, indent=2),
            "```",
            "",
        ]
    )
    text = "\n".join(lines)
    (staging / "DATA_QUALITY_REPORT.md").write_text(text, encoding="utf-8")
    docs = settings.out_dir.parent / "docs" / "DATA_QUALITY_REPORT.md"
    docs.write_text(text, encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relation_exists(con: duckdb.DuckDBPyConnection, name: str) -> bool:
    try:
        con.execute(f"SELECT 1 FROM {name} LIMIT 1").fetchone()
    except duckdb.Error:
        return False
    return True


def _count(con: duckdb.DuckDBPyConnection, table: str) -> int:
    return int(con.execute(f"SELECT count(*) FROM {table}").fetchone()[0])
