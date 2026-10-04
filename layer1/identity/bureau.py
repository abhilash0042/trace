"""Exact bureau link: a deposit CIF equals bank_subject_ref as text.

Names are not compared. A bureau subject with no deposit CIF stays unmatched.
"""

from __future__ import annotations

import duckdb

from layer1.config import IDENTITY_RULE_VERSION


def apply_bureau(con: duckdb.DuckDBPyConnection, as_of: str) -> dict:
    print("current-book: bureau link", flush=True)
    con.execute("SET preserve_insertion_order=false")
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.deposit_cif AS
        SELECT DISTINCT src_customer_ref AS cif
        FROM silver.account
        WHERE source_system = 'DEPOSITS' AND src_customer_ref IS NOT NULL
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.cif_golden AS
        SELECT p.src_customer_ref AS cif, g.golden_id
        FROM identity.person_decision p
        JOIN identity.golden g ON g.cluster_id = p.cluster_id
        WHERE p.source_system = 'DEPOSITS' AND p.decision = 'safe_bridge'
        UNION ALL
        SELECT src_customer_ref, golden_id
        FROM identity.exact_decision
        WHERE source_system = 'DEPOSITS' AND golden_id IS NOT NULL
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.bureau_pull AS
        SELECT
          e.bank_subject_ref AS cif,
          c.golden_id,
          e.bureau_request_id,
          try_cast(nullif(trim(e.pull_date), '') AS DATE) AS pull_date,
          lower(nullif(trim(e.hit_status), '')) AS hit_status,
          try_cast(nullif(trim(e.risk_score), '') AS INTEGER) AS risk_score,
          nullif(trim(e.risk_score_model), '') AS risk_score_model
        FROM external e
        JOIN identity.cif_golden c ON c.cif = e.bank_subject_ref
        WHERE try_cast(nullif(trim(e.pull_date), '') AS DATE) IS NOT NULL
          AND try_cast(nullif(trim(e.pull_date), '') AS DATE) <= DATE '{as_of}'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.bureau_current AS
        SELECT golden_id, cif, pull_date,
               CASE WHEN hit_status IN ('hit', 'no_hit', 'thin_file') THEN hit_status ELSE 'missing' END AS bureau_status,
               risk_score AS bureau_score,
               risk_score_model AS bureau_score_scale,
               NULL::BOOLEAN AS bureau_dfi0812_flag,
               '{IDENTITY_RULE_VERSION}' AS rule_version
        FROM identity.bureau_pull
        QUALIFY row_number() OVER (
          PARTITION BY golden_id
          ORDER BY pull_date DESC, cif, bureau_request_id
        ) = 1
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.bureau_unmatched AS
        SELECT DISTINCT
          'BUREAU' AS source_system,
          e.bank_subject_ref AS source_key,
          CASE
            WHEN d.cif IS NULL THEN 'no_deposit_cif'
            ELSE 'deposit_person_unresolved'
          END AS reason,
          'preview-current-book-v4' AS release_id
        FROM external e
        LEFT JOIN identity.deposit_cif d ON d.cif = e.bank_subject_ref
        LEFT JOIN identity.cif_golden c ON c.cif = e.bank_subject_ref
        WHERE e.bank_subject_ref IS NOT NULL AND trim(e.bank_subject_ref) <> ''
          AND c.golden_id IS NULL
        """
    )
    split = con.execute(
        """
        SELECT count(*) FROM (
          SELECT cif FROM identity.cif_golden GROUP BY 1 HAVING count(DISTINCT golden_id) > 1
        )
        """
    ).fetchone()[0]
    if split:
        raise RuntimeError(f"{split} deposit CIFs point at more than one Golden ID")
    linked, unmatched, conflicts = con.execute(
        """
        SELECT
          (SELECT count(*) FROM identity.bureau_current),
          (SELECT count(*) FROM identity.bureau_unmatched),
          (
            SELECT count(*) FROM (
              SELECT golden_id FROM identity.bureau_pull
              WHERE risk_score IS NOT NULL
              GROUP BY 1
              HAVING count(DISTINCT risk_score) > 1
            )
          )
        """
    ).fetchone()
    print("current-book: bureau counts", int(linked), int(unmatched), int(conflicts), flush=True)
    return {
        "linked_people": int(linked),
        "unmatched_subjects": int(unmatched),
        "score_conflicts": int(conflicts),
        "dfi0812": "no source column; flag left null",
    }
