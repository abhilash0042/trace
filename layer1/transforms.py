"""Deterministic repairs and the one-row Customer 360 join.

These functions run on whatever is already loaded in DuckDB, so the fixture
tests and the full release share one implementation.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

SQL_DIR = Path(__file__).resolve().parent / "sql"


def _exec_file(con: duckdb.DuckDBPyConnection, name: str) -> None:
    con.execute((SQL_DIR / name).read_text(encoding="utf-8"))


def repair_snapshot_ids(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS identity")
    _exec_file(con, "31_snapshot_repair.sql")


def observed_crm_on_or_before(con: duckdb.DuckDBPyConnection) -> None:
    """CRM ids seen on an account, using a repair only when the partner was already observed."""
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.account_crm_asof AS
        WITH raw_obs AS (
          SELECT account_id, crm_customer_id AS observed_id, evidence_date, false AS repaired
          FROM silver.account_monthly_snapshot
        ),
        repaired_obs AS (
          SELECT r.account_id, r.repaired_id AS observed_id, s.evidence_date, true AS repaired
          FROM identity.snapshot_id_repair r
          JOIN silver.account_monthly_snapshot s
            ON s.account_id = r.account_id AND s.crm_customer_id = r.raw_id
        )
        SELECT * FROM raw_obs
        UNION ALL
        SELECT * FROM repaired_obs
        """
    )


def repair_case_customers(con: duckdb.DuckDBPyConnection) -> None:
    """One account-anchored edit, and only if that partner was seen on or before the case opened."""
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.case_repair_joined AS
        SELECT b.case_id, b.raw_id, b.case_open_date, o.observed_id, o.evidence_date
        FROM (
          SELECT case_id, coll_customer_ref AS raw_id, case_open_date, account_id
          FROM silver.case_account ca
          ANTI JOIN silver.customers c ON c.crm_customer_id = ca.coll_customer_ref
        ) b
        JOIN identity.account_crm_asof o ON o.account_id = b.account_id
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.case_customer_repair AS
        WITH candidates AS (
          SELECT j.case_id, j.raw_id, j.observed_id AS repaired_id
          FROM identity.case_repair_joined j
          SEMI JOIN silver.customers c ON c.crm_customer_id = j.observed_id
          WHERE j.evidence_date <= j.case_open_date
            AND levenshtein(j.raw_id, j.observed_id) = 1
          GROUP BY 1, 2, 3
        )
        SELECT case_id, raw_id, repaired_id, 'case_ref_account_one_edit' AS method
        FROM candidates
        QUALIFY count(*) OVER (PARTITION BY case_id) = 1
        """
    )


def repair_contact_cases(con: duckdb.DuckDBPyConnection) -> None:
    """Strip a trailing X only when the contact's own customer owns exactly one matching case."""
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.contact_repair_joined AS
        SELECT
          b.contact_id,
          b.raw_case_id,
          b.event_date,
          cs.case_id AS repaired_case_id,
          cs.case_open_date
        FROM (
          SELECT contact_id, case_id AS raw_case_id, crm_customer_id, event_date
          FROM silver.contact_history ch
          ANTI JOIN silver.collections_cases cs ON cs.case_id = ch.case_id
          WHERE ch.case_id LIKE '%X'
        ) b
        JOIN silver.collections_cases cs ON cs.coll_customer_ref = b.crm_customer_id
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.contact_case_repair AS
        SELECT contact_id, raw_case_id, repaired_case_id, 'contact_case_suffix' AS method
        FROM identity.contact_repair_joined
        WHERE case_open_date <= event_date
          AND left(repaired_case_id, 8) = left(replace(raw_case_id, 'X', ''), 8)
          AND right(repaired_case_id, 5) = right(replace(raw_case_id, 'X', ''), 5)
          AND levenshtein(replace(raw_case_id, 'X', ''), repaired_case_id) = 1
        QUALIFY count(*) OVER (PARTITION BY contact_id) = 1
        """
    )


def build_c360(con: duckdb.DuckDBPyConnection) -> None:
    """Join summaries that are already one row per golden id. Money is summed once."""
    con.execute("CREATE SCHEMA IF NOT EXISTS gold")
    dupes = con.execute(
        """
        SELECT count(*) FROM (
          SELECT golden_id, account_key
          FROM gold.primary_edge
          GROUP BY 1, 2
          HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    if dupes:
        raise RuntimeError(f"primary edge is not unique; refusing to sum {dupes} duplicated accounts")
    con.execute(
        """
        CREATE OR REPLACE TABLE gold.s_account AS
        SELECT
          golden_id,
          count(*) AS n_accounts,
          max(dpd) AS max_dpd_primary_all,
          count(*) FILTER (WHERE dpd IS NULL) AS n_accounts_dpd_unknown,
          sum(past_due) FILTER (WHERE currency = 'CAD') AS past_due_cad,
          sum(past_due) FILTER (WHERE currency = 'USD') AS past_due_usd
        FROM gold.primary_edge
        GROUP BY 1
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE gold.c360_customer AS
        SELECT
          p.golden_id,
          p.as_of_date,
          p.release_id,
          p.identity_status,
          a.n_accounts,
          a.max_dpd_primary_all,
          a.n_accounts_dpd_unknown,
          a.past_due_cad,
          a.past_due_usd,
          p.cease_contact,
          p.national_dncl_telemarketing_only
        FROM gold.golden_person p
        LEFT JOIN gold.s_account a USING (golden_id)
        """
    )
