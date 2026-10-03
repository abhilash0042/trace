"""Current-book identity on the full release, then a preview Layer 2 can read.

Exact phone and name rules are not applied here. People the bridge cannot reach
are absent from this preview, so their Golden IDs are not allocated early.
"""

from __future__ import annotations

import csv
import hashlib
import json
import secrets
import time
from pathlib import Path

import duckdb

from layer1.bronze import connect, ensure_views
from layer1.config import IDENTITY_RULE_VERSION, Settings
from layer1.contracts import schema_catalog
from layer1.identity.allocation import golden_id
from layer1.identity.clusters import assign_clusters
from layer1.transforms import repair_snapshot_ids

PREVIEW_RELEASE = "preview-current-book-v4"


def run_current_book(settings: Settings) -> dict:
    started = time.perf_counter()
    con = connect(settings)
    con.execute("SET memory_limit = '8GB'")
    salt = _load_salt(settings.salt_file)
    try:
        _stage(con, "bronze views")
        ensure_views(settings, con)
        if _observations_ready(con):
            print("current-book: resume after observations", flush=True)
        else:
            _stage(con, "silver")
            _build_silver(con, settings.as_of_date)
            unparsed = con.execute(
                "SELECT count(*) FROM silver.account_monthly_snapshot WHERE evidence_date IS NULL"
            ).fetchone()[0]
            if unparsed:
                raise RuntimeError(f"{unparsed} snapshot month-end dates did not parse")
            _stage(con, "crm edges")
            _build_clusters(con)
            _stage(con, "snapshot repair")
            repair_snapshot_ids(con)
            _stage(con, "bridge")
        _build_bridge(con, settings.as_of_date, salt, skip_observations=_observations_ready(con))
        _stage(con, "exact rules")
        from layer1.identity.exact import apply_exact_rules

        apply_exact_rules(con, salt)
        _stage(con, "case repair")
        from layer1.identity.bureau import apply_bureau
        from layer1.identity.events import apply_events, prepare_repairs

        repair_report = prepare_repairs(con)
        _stage(con, "cases and customer rows")
        _build_cases(con)
        bureau_report = apply_bureau(con, settings.as_of_date)
        event_report = apply_events(con, settings.as_of_date)
        _build_c360(con, settings.as_of_date)
        _stage(con, "preview files")
        destination = settings.out_dir / "layer2_preview"
        report = _export(con, destination, settings.as_of_date)
        report["case_repairs"] = repair_report
        report["bureau"] = bureau_report
        report["events"] = event_report
    finally:
        con.close()
    report["elapsed_seconds"] = round(time.perf_counter() - started, 1)
    report["status"] = "ok"
    return report


def rebuild_events(settings: Settings) -> dict:
    """Rebuild contacts, offers, and the customer row from the identity already stored."""
    started = time.perf_counter()
    con = connect(settings)
    con.execute("SET memory_limit = '8GB'")
    con.execute("SET preserve_insertion_order=false")
    try:
        ensure_views(settings, con)
        from layer1.identity.events import apply_events

        report = apply_events(con, settings.as_of_date)
        _build_c360(con, settings.as_of_date)
        _refresh_event_gold(con)
    finally:
        con.close()
    report["elapsed_seconds"] = round(time.perf_counter() - started, 1)
    report["status"] = "ok"
    return report


def _refresh_event_gold(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS gold")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.review_queue AS
        SELECT 'CRM:' || left_id || ':' || right_id AS review_id,
               'crm_cluster_conflict' AS reason,
               'CRM' AS source_system, left_id AS source_key,
               '{PREVIEW_RELEASE}' AS release_id
        FROM identity.crm_refused
        UNION ALL
        SELECT 'BRIDGE:' || source_system || ':' || src_customer_ref,
               coalesce(review_reason, 'bridge_review'),
               source_system, src_customer_ref, '{PREVIEW_RELEASE}'
        FROM identity.person_decision
        WHERE decision = 'review'
        UNION ALL
        SELECT 'EXACT:' || source_system || ':' || src_customer_ref,
               coalesce(reason, outcome),
               source_system, src_customer_ref, '{PREVIEW_RELEASE}'
        FROM identity.exact_decision
        WHERE outcome = 'review_pending'
        UNION ALL
        SELECT 'CONTACT:' || contact_id, 'event_customer_case_customer_disagree',
               'contact_history', contact_id, '{PREVIEW_RELEASE}'
        FROM identity.contact_review
        UNION ALL
        SELECT 'PROMISE:' || promise_id, 'event_customer_case_customer_disagree',
               'promises_to_pay', promise_id, '{PREVIEW_RELEASE}'
        FROM identity.promise_review
        UNION ALL
        SELECT 'NOTE:' || note_id, 'event_customer_case_customer_disagree',
               'agent_notes', note_id, '{PREVIEW_RELEASE}'
        FROM identity.note_review
        UNION ALL
        SELECT 'TRANSCRIPT:' || transcript_id, 'event_customer_case_customer_disagree',
               'call_transcripts', transcript_id, '{PREVIEW_RELEASE}'
        FROM identity.transcript_review
        UNION ALL
        SELECT 'CASE:' || case_id, 'case_customer_two_candidates',
               'collections_cases', case_id, '{PREVIEW_RELEASE}'
        FROM identity.case_review
        UNION ALL
        SELECT 'OFFER:' || offer_id, 'offer_version_unresolved',
               'offers', offer_id, '{PREVIEW_RELEASE}'
        FROM identity.offer_review
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE gold.contact_event AS
        SELECT event_id, golden_id, case_id, event_ts, is_attempt, is_rpc, is_system,
               channel_clean, contact_hour_from_ts, hour_disagreement, release_id
        FROM identity.contact_event
        """
    )
    con.execute("CREATE OR REPLACE TABLE gold.promise_event AS SELECT * FROM identity.promise_event")
    con.execute("CREATE OR REPLACE TABLE gold.note_ref AS SELECT * FROM identity.note_ref")
    con.execute("CREATE OR REPLACE TABLE gold.transcript_ref AS SELECT * FROM identity.transcript_ref")


def _stage(con: duckdb.DuckDBPyConnection, name: str) -> None:
    del con
    print(f"current-book: {name}", flush=True)


def _load_salt(path: Path) -> str:
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    salt = secrets.token_hex(32)
    path.write_text(salt, encoding="utf-8")
    return salt


def _flag(column: str) -> str:
    return (
        f"CASE lower(trim(coalesce({column}, ''))) "
        "WHEN 'true' THEN TRUE WHEN '1' THEN TRUE "
        "WHEN 'false' THEN FALSE WHEN '0' THEN FALSE ELSE NULL END"
    )


def _money(column: str) -> str:
    return f"try_cast(nullif(trim({column}), '') AS DECIMAL(20,2))"


def _int(column: str) -> str:
    return f"try_cast(nullif(trim({column}), '') AS INTEGER)"


def _build_silver(con: duckdb.DuckDBPyConnection, as_of: str) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS silver")
    con.execute(
        """
        CREATE OR REPLACE MACRO dob_date(raw) AS (
          CASE
            WHEN raw IS NULL OR trim(raw) = '' THEN NULL
            WHEN regexp_full_match(trim(raw), '^[0-9]{8}$') THEN try_strptime(trim(raw), '%Y%m%d')::DATE
            WHEN regexp_full_match(trim(raw), '^[0-9]{4}-[0-9]{2}-[0-9]{2}$') THEN try_cast(trim(raw) AS DATE)
            WHEN regexp_full_match(trim(raw), '^[0-9]{4}/[0-9]{2}/[0-9]{2}$') THEN try_strptime(trim(raw), '%Y/%m/%d')::DATE
            WHEN regexp_full_match(trim(raw), '^[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{4}$')
             AND try_cast(regexp_extract(trim(raw), '^([0-9]{1,2})', 1) AS INTEGER) > 12
             AND try_cast(regexp_extract(trim(raw), '^[0-9]{1,2}[/-]([0-9]{1,2})', 1) AS INTEGER) BETWEEN 1 AND 12
              THEN make_date(
                try_cast(regexp_extract(trim(raw), '([0-9]{4})$', 1) AS INTEGER),
                try_cast(regexp_extract(trim(raw), '^[0-9]{1,2}[/-]([0-9]{1,2})', 1) AS INTEGER),
                try_cast(regexp_extract(trim(raw), '^([0-9]{1,2})', 1) AS INTEGER))
            WHEN regexp_full_match(trim(raw), '^[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{4}$')
             AND try_cast(regexp_extract(trim(raw), '^[0-9]{1,2}[/-]([0-9]{1,2})', 1) AS INTEGER) > 12
             AND try_cast(regexp_extract(trim(raw), '^([0-9]{1,2})', 1) AS INTEGER) BETWEEN 1 AND 12
              THEN make_date(
                try_cast(regexp_extract(trim(raw), '([0-9]{4})$', 1) AS INTEGER),
                try_cast(regexp_extract(trim(raw), '^([0-9]{1,2})', 1) AS INTEGER),
                try_cast(regexp_extract(trim(raw), '^[0-9]{1,2}[/-]([0-9]{1,2})', 1) AS INTEGER))
            ELSE NULL
          END
        )
        """
    )
    con.execute(
        """
        CREATE OR REPLACE MACRO dob_ambiguous(raw) AS (
          raw IS NOT NULL AND trim(raw) <> ''
          AND regexp_full_match(trim(raw), '^[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{4}$')
          AND try_cast(regexp_extract(trim(raw), '^([0-9]{1,2})', 1) AS INTEGER) BETWEEN 1 AND 12
          AND try_cast(regexp_extract(trim(raw), '^[0-9]{1,2}[/-]([0-9]{1,2})', 1) AS INTEGER) BETWEEN 1 AND 12
        )
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE silver.customers AS
        SELECT
          crm_customer_id,
          nullif(trim(national_id_hash), '') AS national_id_hash,
          nullif(trim(duplicate_of_crm_id), '') AS duplicate_of_crm_id,
          try_cast(nullif(trim(date_of_birth), '') AS DATE) AS date_of_birth,
          nullif(trim(name_suffix), '') AS name_suffix,
          nullif(trim(first_name), '') AS first_name,
          nullif(trim(last_name), '') AS last_name,
          nullif(trim(province_code), '') AS province_code,
          nullif(trim(preferred_language), '') AS preferred_language,
          nullif(trim(time_zone), '') AS time_zone,
          {_flag('is_deleted')} AS is_deleted,
          {_flag('cease_communication_flag')} AS cease_contact,
          try_cast(nullif(trim(cease_communication_date), '') AS DATE) AS cease_contact_effective_date,
          {_flag('internal_do_not_call_flag')} AS internal_do_not_call,
          {_flag('deceased_flag')} AS deceased,
          try_cast(nullif(trim(deceased_notified_date), '') AS DATE) AS deceased_effective_date,
          {_flag('bankruptcy_flag')} AS bankruptcy,
          {_flag('consumer_proposal_flag')} AS consumer_proposal,
          try_cast(nullif(trim(insolvency_filed_date), '') AS DATE) AS insolvency_effective_date,
          {_flag('national_dncl_flag')} AS national_dncl_telemarketing_only,
          {_flag('casl_express_consent_email')} AS casl_email_marketing_consent,
          try_cast(nullif(trim(casl_consent_date), '') AS DATE) AS casl_email_marketing_consent_effective_date
        FROM customers
        WHERE crm_customer_id IS NOT NULL AND trim(crm_customer_id) <> ''
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE silver.account AS
        SELECT * FROM (
          SELECT
            'CARDS' AS source_system,
            card_account_id AS account_key,
            src_customer_ref,
            'card' AS family,
            'CAD' AS currency,
            try_cast(nullif(trim(open_date), '') AS DATE) AS open_date,
            lower(trim(account_status)) = 'active' AS is_open,
            {_int('dpd')} AS dpd,
            TRUE AS dpd_applicable,
            {_money('past_due_amount')} AS past_due,
            {_money('current_balance')} AS balance_owed,
            NULL::DECIMAL(20,2) AS balance_held,
            NULL::DECIMAL(20,2) AS overdraft_drawn,
            dob_date(cardholder_dob_raw) AS person_dob,
            dob_ambiguous(cardholder_dob_raw) AS person_dob_ambiguous,
            NULL::VARCHAR AS co_borrower_ref,
            NULL::VARCHAR AS joint_holder_ref
          FROM card_accounts
          UNION ALL
          SELECT
            'LENDING', loan_id, src_customer_ref, 'loan', 'CAD',
            try_cast(nullif(trim(origination_date), '') AS DATE),
            nullif(trim(chargeoff_date), '') IS NULL,
            {_int('dpd')}, TRUE,
            {_money('past_due_amount')}, {_money('principal_balance')},
            NULL::DECIMAL(20,2), NULL::DECIMAL(20,2),
            dob_date(borrower_dob_raw), dob_ambiguous(borrower_dob_raw),
            nullif(trim(co_borrower_ref), ''), NULL::VARCHAR
          FROM loan_accounts
          UNION ALL
          SELECT
            'DEPOSITS', deposit_account_id, src_customer_ref, 'deposit',
            coalesce(nullif(trim(currency), ''), 'CAD'),
            try_cast(nullif(trim(open_date), '') AS DATE),
            lower(trim(account_status)) = 'active',
            {_int('overdraft_dpd')},
            coalesce(try_cast(nullif(trim(overdraft_limit), '') AS DOUBLE), 0) > 0
              OR coalesce(try_cast(nullif(trim(overdraft_used), '') AS DOUBLE), 0) > 0,
            NULL::DECIMAL(20,2),
            NULL::DECIMAL(20,2),
            {_money('current_balance')},
            {_money('overdraft_used')},
            dob_date(holder_dob_raw),
            dob_ambiguous(holder_dob_raw),
            NULL::VARCHAR,
            nullif(trim(joint_holder_ref), '')
          FROM deposit_accounts
        )
        WHERE account_key IS NOT NULL AND trim(account_key) <> ''
          AND src_customer_ref IS NOT NULL AND trim(src_customer_ref) <> ''
          AND (open_date IS NULL OR open_date <= DATE '{as_of}')
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE silver.account_monthly_snapshot AS
        SELECT
          account_id,
          crm_customer_id,
          CASE
            WHEN month_end_date IS NULL OR trim(month_end_date) = '' THEN NULL
            WHEN regexp_full_match(trim(month_end_date), '^[0-9]{8}$')
              THEN try_strptime(trim(month_end_date), '%Y%m%d')::DATE
            WHEN regexp_full_match(trim(month_end_date), '^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
              THEN try_cast(trim(month_end_date) AS DATE)
            WHEN regexp_full_match(trim(month_end_date), '^[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}$')
              THEN CASE
                WHEN try_cast(split_part(trim(month_end_date), '/', 1) AS INTEGER) > 12
                 AND try_cast(split_part(trim(month_end_date), '/', 2) AS INTEGER) BETWEEN 1 AND 12
                  THEN make_date(
                    try_cast(split_part(trim(month_end_date), '/', 3) AS INTEGER),
                    try_cast(split_part(trim(month_end_date), '/', 2) AS INTEGER),
                    try_cast(split_part(trim(month_end_date), '/', 1) AS INTEGER))
                WHEN try_cast(split_part(trim(month_end_date), '/', 2) AS INTEGER) > 12
                 AND try_cast(split_part(trim(month_end_date), '/', 1) AS INTEGER) BETWEEN 1 AND 12
                  THEN make_date(
                    try_cast(split_part(trim(month_end_date), '/', 3) AS INTEGER),
                    try_cast(split_part(trim(month_end_date), '/', 1) AS INTEGER),
                    try_cast(split_part(trim(month_end_date), '/', 2) AS INTEGER))
                ELSE NULL
              END
            ELSE NULL
          END AS evidence_date
        FROM account_monthly_snapshot
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE silver.salary_observation AS
        SELECT
          deposit_account_id AS account_key,
          crm_customer_id,
          last_day(try_cast(credit_month || '-01' AS DATE)) AS evidence_date
        FROM salary_credit_history
        WHERE credit_month IS NOT NULL
          AND regexp_full_match(trim(credit_month), '^[0-9]{{4}}-[0-9]{{2}}$')
          AND last_day(try_cast(credit_month || '-01' AS DATE)) <= DATE '{as_of}'
        """
    )


def _build_clusters(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS identity")
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.crm_edge AS
        WITH hashed AS (
          SELECT national_id_hash
          FROM silver.customers
          WHERE national_id_hash IS NOT NULL
          GROUP BY 1
          HAVING count(*) = 2
        )
        SELECT a.crm_customer_id AS left_id, b.crm_customer_id AS right_id, 'national_id_hash' AS method
        FROM silver.customers a
        JOIN silver.customers b
          ON a.national_id_hash = b.national_id_hash
         AND a.crm_customer_id < b.crm_customer_id
        SEMI JOIN hashed h ON h.national_id_hash = a.national_id_hash
        UNION ALL
        SELECT s.crm_customer_id, s.duplicate_of_crm_id, 'crm_duplicate_hint'
        FROM silver.customers s
        JOIN silver.customers t ON t.crm_customer_id = s.duplicate_of_crm_id
        WHERE s.duplicate_of_crm_id IS NOT NULL
          AND s.crm_customer_id <> s.duplicate_of_crm_id
          AND NOT t.is_deleted
        """
    )
    profiles = {
        row[0]: {"dob": row[1], "suffix": row[2], "hash": row[3]}
        for row in con.execute(
            """
            SELECT crm_customer_id, cast(date_of_birth AS VARCHAR), name_suffix, national_id_hash
            FROM silver.customers
            """
        ).fetchall()
    }
    edges = con.execute("SELECT left_id, right_id, method FROM identity.crm_edge").fetchall()
    anchors, refused = assign_clusters(list(edges), profiles)
    methods = {person_id: "crm_anchor" for person_id in profiles}
    for left, right, method in edges:
        if anchors.get(left) == anchors.get(right) and (left, right, method) not in set(refused):
            for person_id in (left, right):
                if methods[person_id] == "crm_anchor":
                    methods[person_id] = method
    linked = [
        (person_id, anchors[person_id], methods[person_id])
        for person_id in profiles
        if methods[person_id] != "crm_anchor"
    ]
    con.execute("CREATE OR REPLACE TABLE identity.crm_linked (crm_customer_id VARCHAR, cluster_id VARCHAR, method VARCHAR)")
    if linked:
        con.executemany("INSERT INTO identity.crm_linked VALUES (?, ?, ?)", linked)
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.crm_member AS
        SELECT
          c.crm_customer_id,
          coalesce(x.cluster_id, c.crm_customer_id) AS cluster_id,
          coalesce(x.method, 'crm_anchor') AS method
        FROM silver.customers c
        LEFT JOIN identity.crm_linked x USING (crm_customer_id)
        """
    )
    con.execute("CREATE OR REPLACE TABLE identity.crm_refused (left_id VARCHAR, right_id VARCHAR, method VARCHAR)")
    if refused:
        con.executemany("INSERT INTO identity.crm_refused VALUES (?, ?, ?)", refused)


def _relation_exists(con: duckdb.DuckDBPyConnection, name: str) -> bool:
    try:
        con.execute(f"SELECT 1 FROM {name} LIMIT 1").fetchone()
    except duckdb.Error:
        return False
    return True


def _table_ready(con: duckdb.DuckDBPyConnection, name: str) -> bool:
    try:
        count = con.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
    except duckdb.Error:
        return False
    return count > 1_000_000


def _observations_ready(con: duckdb.DuckDBPyConnection) -> bool:
    try:
        count = con.execute("SELECT count(*) FROM identity.observation").fetchone()[0]
    except duckdb.Error:
        return False
    return count > 1_000_000


def _build_bridge(con: duckdb.DuckDBPyConnection, as_of: str, salt: str, skip_observations: bool = False) -> None:
    if not skip_observations:
        print("current-book: observations", flush=True)
        con.execute(
            f"""
            CREATE OR REPLACE TABLE identity.observation AS
            SELECT s.account_id AS account_key,
                   coalesce(r.repaired_id, s.crm_customer_id) AS crm_customer_id,
                   s.evidence_date
            FROM silver.account_monthly_snapshot s
            LEFT JOIN identity.snapshot_id_repair r
              ON r.account_id = s.account_id AND r.raw_id = s.crm_customer_id
            WHERE s.evidence_date IS NOT NULL AND s.evidence_date <= DATE '{as_of}'
            """
        )
        con.execute(
            """
            INSERT INTO identity.observation
            SELECT account_key, crm_customer_id, evidence_date
            FROM silver.salary_observation
            WHERE evidence_date IS NOT NULL
            """
        )
    print("current-book: account decisions", flush=True)
    con.execute("SET preserve_insertion_order=false")
    if not _table_ready(con, "identity.obs_account"):
        con.execute(
            """
            CREATE OR REPLACE TABLE identity.obs_member AS
            SELECT o.account_key, o.evidence_date, m.cluster_id,
                   (o.crm_customer_id IS NOT NULL AND m.crm_customer_id IS NULL) AS unresolved
            FROM identity.observation o
            LEFT JOIN identity.crm_member m ON m.crm_customer_id = o.crm_customer_id
            """
        )
        print("current-book: observations attached to accounts", flush=True)
        con.execute(
            """
            CREATE OR REPLACE TABLE identity.obs_account AS
            SELECT o.account_key, o.evidence_date, o.cluster_id, o.unresolved,
                   a.open_date, a.source_system, a.src_customer_ref, a.person_dob, a.person_dob_ambiguous
            FROM identity.obs_member o
            JOIN silver.account a ON a.account_key = o.account_key
            """
        )
    if not _table_ready(con, "identity.window_cluster"):
        print("current-book: window counts", flush=True)
        con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.window_cluster AS
        SELECT account_key, cluster_id,
               count(*) AS n_rows,
               count(*) FILTER (WHERE unresolved) AS n_unresolved
        FROM identity.obs_account
        WHERE open_date IS NOT NULL
          AND evidence_date >= open_date
          AND evidence_date <= DATE '{as_of}'
        GROUP BY account_key, cluster_id
        """
    )
    if not _relation_exists(con, "identity.person_decision"):
        print("current-book: judged accounts", flush=True)
        con.execute(
            """
            CREATE OR REPLACE TABLE identity.account_judged AS
            SELECT
              a.account_key,
              a.source_system,
              a.src_customer_ref,
              a.open_date,
              a.person_dob,
              a.person_dob_ambiguous,
              coalesce(s.n_obs, 0) AS n_obs,
              coalesce(s.n_unresolved, 0) AS n_unresolved,
              coalesce(s.n_clusters, 0) AS n_clusters,
              s.cluster_id
            FROM silver.account a
            LEFT JOIN (
              SELECT account_key,
                     sum(n_rows)::BIGINT AS n_obs,
                     sum(n_unresolved)::BIGINT AS n_unresolved,
                     count(cluster_id) AS n_clusters,
                     min(cluster_id) AS cluster_id
              FROM identity.window_cluster
              GROUP BY account_key
            ) s ON s.account_key = a.account_key
            """
        )
        con.execute(
            """
            CREATE OR REPLACE TABLE identity.dob_conflict_account AS
            SELECT j.account_key
            FROM identity.account_judged j
            JOIN identity.crm_member m ON m.cluster_id = j.cluster_id
            JOIN silver.customers c ON c.crm_customer_id = m.crm_customer_id
            WHERE j.n_clusters = 1
              AND j.n_unresolved = 0
              AND j.person_dob IS NOT NULL
              AND NOT j.person_dob_ambiguous
              AND c.date_of_birth IS NOT NULL
              AND c.date_of_birth <> j.person_dob
            GROUP BY j.account_key
            """
        )
        con.execute(
            """
            CREATE OR REPLACE TABLE identity.account_link AS
            SELECT
              j.account_key,
              j.source_system,
              j.src_customer_ref,
              j.cluster_id,
              CASE
                WHEN j.open_date IS NULL THEN 'open_date_blocked'
                WHEN j.n_obs = 0 THEN 'no_observation'
                WHEN j.n_unresolved > 0 OR j.n_clusters <> 1 THEN 'ambiguous'
                WHEN d.account_key IS NOT NULL THEN 'hard_conflict'
                ELSE 'safe_account'
              END AS status
            FROM identity.account_judged j
            LEFT JOIN identity.dob_conflict_account d USING (account_key)
            """
        )
        con.execute(
            """
            CREATE OR REPLACE TABLE identity.person_decision AS
            SELECT
              source_system,
              src_customer_ref,
              CASE
                WHEN count(*) FILTER (WHERE status IN ('open_date_blocked', 'ambiguous', 'hard_conflict')) > 0
                  THEN 'review'
                WHEN count(DISTINCT cluster_id) FILTER (WHERE status = 'safe_account') > 1 THEN 'review'
                WHEN count(*) FILTER (WHERE status = 'safe_account') > 0 THEN 'safe_bridge'
                ELSE 'no_bridge'
              END AS decision,
              min(cluster_id) FILTER (WHERE status = 'safe_account') AS cluster_id,
              CASE
                WHEN count(*) FILTER (WHERE status = 'hard_conflict') > 0 THEN 'hard_conflict'
                WHEN count(*) FILTER (WHERE status = 'ambiguous') > 0 THEN 'ambiguous'
                WHEN count(*) FILTER (WHERE status = 'open_date_blocked') > 0 THEN 'open_date_blocked'
                ELSE NULL
              END AS review_reason
            FROM identity.account_link
            GROUP BY 1, 2
            """
        )
    print("current-book: golden ids", flush=True)
    cluster_ids = [row[0] for row in con.execute("SELECT DISTINCT cluster_id FROM identity.crm_member").fetchall()]
    golden_file = Path("work/tmp/golden_ids.csv")
    golden_file.parent.mkdir(parents=True, exist_ok=True)
    with golden_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        for cluster_id in cluster_ids:
            writer.writerow([cluster_id, golden_id(salt, "CRM:" + cluster_id), IDENTITY_RULE_VERSION])
    golden_sql = str(golden_file).replace("\\", "/").replace("'", "''")
    con.execute("CREATE OR REPLACE TABLE identity.golden (cluster_id VARCHAR, golden_id VARCHAR, rule_version VARCHAR)")
    con.execute(f"COPY identity.golden FROM '{golden_sql}' (HEADER false)")
    golden_file.unlink()
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.primary_edge AS
        SELECT g.golden_id, a.account_key, 'primary' AS role
        FROM identity.account_link a
        JOIN identity.person_decision p
          ON p.source_system = a.source_system AND p.src_customer_ref = a.src_customer_ref
        JOIN identity.golden g ON g.cluster_id = p.cluster_id
        WHERE p.decision = 'safe_bridge' AND a.status = 'safe_account'
        """
    )
    duplicates = con.execute(
        """
        SELECT count(*) FROM (
          SELECT golden_id, account_key FROM identity.primary_edge
          GROUP BY 1, 2 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    if duplicates:
        raise RuntimeError(f"{duplicates} duplicate primary edges")
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.secondary_edge AS
        SELECT g.golden_id, a.account_key, 'co_borrower' AS role
        FROM silver.account a
        JOIN identity.person_decision p
          ON p.source_system = 'LENDING' AND p.src_customer_ref = a.co_borrower_ref
        JOIN identity.golden g ON g.cluster_id = p.cluster_id
        WHERE a.family = 'loan'
          AND p.decision = 'safe_bridge'
          AND a.co_borrower_ref <> a.src_customer_ref
        UNION ALL
        SELECT g.golden_id, a.account_key, 'joint_holder'
        FROM silver.account a
        JOIN identity.person_decision p
          ON p.source_system = 'DEPOSITS' AND p.src_customer_ref = a.joint_holder_ref
        JOIN identity.golden g ON g.cluster_id = p.cluster_id
        WHERE a.family = 'deposit'
          AND p.decision = 'safe_bridge'
          AND a.joint_holder_ref <> a.src_customer_ref
        """
    )


def _build_cases(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.case_linked AS
        SELECT
          cs.case_id,
          g.golden_id,
          nullif(trim(cs.outcome), '') AS outcome,
          nullif(trim(cs.case_status), '') AS case_status,
          {_money('cs.total_overdue')} AS overdue_cad,
          {_money('cs.total_exposure')} AS exposure_cad,
          {_int('cs.current_dpd')} AS dpd,
          nullif(trim(cs.current_bucket), '') AS bucket_stored,
          nullif(trim(cs.queue), '') AS queue,
          nullif(trim(cs.current_treatment), '') AS treatment,
          {_flag('cs.insolvency_hold_flag')} AS insolvency_hold,
          {_flag('cs.deceased_hold_flag')} AS deceased_hold,
          CASE
            WHEN {_int('cs.current_dpd')} IS NULL THEN NULL
            WHEN {_int('cs.current_dpd')} = 0 THEN '0'
            WHEN {_int('cs.current_dpd')} <= 30 THEN '1-30'
            WHEN {_int('cs.current_dpd')} <= 60 THEN '31-60'
            WHEN {_int('cs.current_dpd')} <= 90 THEN '61-90'
            WHEN {_int('cs.current_dpd')} <= 120 THEN '91-120'
            WHEN {_int('cs.current_dpd')} <= 150 THEN '121-150'
            WHEN {_int('cs.current_dpd')} <= 180 THEN '151-180'
            ELSE '181+'
          END AS bucket_recomputed
        FROM collections_cases cs
        LEFT JOIN identity.case_customer_repair r ON r.case_id = cs.case_id
        JOIN identity.crm_member m ON m.crm_customer_id = coalesce(r.repaired_id, cs.coll_customer_ref)
        JOIN identity.golden g ON g.cluster_id = m.cluster_id
        """
    )
    duplicated = con.execute(
        """
        SELECT count(*) FROM (
          SELECT case_id FROM identity.case_linked GROUP BY 1 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    if duplicated:
        raise RuntimeError(f"{duplicated} cases linked more than once")


def _build_c360(con: duckdb.DuckDBPyConnection, as_of: str) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS gold")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.c360_customer AS
        WITH account_sum AS (
          SELECT
            e.golden_id,
            count(*) AS n_accounts,
            count(*) FILTER (WHERE a.is_open) AS n_open_accounts,
            count(*) FILTER (WHERE a.family = 'card') AS n_card,
            count(*) FILTER (WHERE a.family = 'loan') AS n_loan,
            count(*) FILTER (WHERE a.family = 'deposit') AS n_deposit,
            max(a.dpd) AS max_dpd_primary_all,
            max(a.dpd) FILTER (WHERE a.is_open AND a.dpd_applicable) AS max_dpd_primary_open,
            count(*) FILTER (WHERE a.dpd IS NULL AND a.dpd_applicable) AS n_accounts_dpd_unknown,
            sum(a.past_due) FILTER (WHERE a.currency = 'CAD' AND a.family IN ('card', 'loan')) AS past_due_cad,
            sum(a.past_due) FILTER (WHERE a.currency = 'USD' AND a.family IN ('card', 'loan')) AS past_due_usd,
            sum(a.balance_owed) FILTER (WHERE a.currency = 'CAD') AS balance_owed_cad,
            sum(a.balance_owed) FILTER (WHERE a.currency = 'USD') AS balance_owed_usd,
            sum(a.balance_held) FILTER (WHERE a.currency = 'CAD') AS deposits_held_cad,
            sum(a.balance_held) FILTER (WHERE a.currency = 'USD') AS deposits_held_usd,
            sum(a.overdraft_drawn) FILTER (WHERE a.currency = 'CAD') AS overdraft_drawn_cad,
            sum(a.overdraft_drawn) FILTER (WHERE a.currency = 'USD') AS overdraft_drawn_usd,
            count(*) FILTER (WHERE a.family IN ('card', 'loan') AND a.currency = 'CAD') AS past_due_cad_eligible_count,
            count(*) FILTER (WHERE a.family IN ('card', 'loan') AND a.currency = 'CAD' AND a.past_due IS NOT NULL) AS past_due_cad_known_count,
            count(*) FILTER (WHERE a.family IN ('card', 'loan') AND a.currency = 'USD') AS past_due_usd_eligible_count,
            count(*) FILTER (WHERE a.family IN ('card', 'loan') AND a.currency = 'USD' AND a.past_due IS NOT NULL) AS past_due_usd_known_count,
            count(*) FILTER (WHERE a.currency = 'CAD' AND a.family IN ('card', 'loan')) AS balance_owed_cad_eligible_count,
            count(*) FILTER (WHERE a.currency = 'CAD' AND a.family IN ('card', 'loan') AND a.balance_owed IS NOT NULL) AS balance_owed_cad_known_count,
            count(*) FILTER (WHERE a.currency = 'USD' AND a.family IN ('card', 'loan')) AS balance_owed_usd_eligible_count,
            count(*) FILTER (WHERE a.currency = 'USD' AND a.family IN ('card', 'loan') AND a.balance_owed IS NOT NULL) AS balance_owed_usd_known_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'CAD') AS deposits_held_cad_eligible_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'CAD' AND a.balance_held IS NOT NULL) AS deposits_held_cad_known_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'USD') AS deposits_held_usd_eligible_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'USD' AND a.balance_held IS NOT NULL) AS deposits_held_usd_known_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'CAD' AND a.dpd_applicable) AS overdraft_drawn_cad_eligible_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'CAD' AND a.dpd_applicable AND a.overdraft_drawn IS NOT NULL) AS overdraft_drawn_cad_known_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'USD' AND a.dpd_applicable) AS overdraft_drawn_usd_eligible_count,
            count(*) FILTER (WHERE a.family = 'deposit' AND a.currency = 'USD' AND a.dpd_applicable AND a.overdraft_drawn IS NOT NULL) AS overdraft_drawn_usd_known_count
          FROM identity.primary_edge e
          JOIN silver.account a USING (account_key)
          GROUP BY 1
        ),
        secondary AS (
          SELECT
            e.golden_id,
            count(*) FILTER (WHERE e.role = 'joint_holder') AS n_joint_holder_roles,
            count(*) FILTER (WHERE e.role = 'co_borrower') AS n_co_borrower_roles,
            sum(a.past_due) FILTER (WHERE a.currency = 'CAD') AS secondary_past_due_cad,
            sum(a.past_due) FILTER (WHERE a.currency = 'USD') AS secondary_past_due_usd,
            sum(a.balance_owed) FILTER (WHERE a.currency = 'CAD') AS secondary_balance_owed_cad,
            sum(a.balance_owed) FILTER (WHERE a.currency = 'USD') AS secondary_balance_owed_usd
          FROM identity.secondary_edge e
          JOIN silver.account a USING (account_key)
          GROUP BY 1
        ),
        stops AS (
          SELECT
            m.cluster_id,
            CASE WHEN count(*) FILTER (WHERE c.cease_contact) > 0 THEN TRUE
                 WHEN count(*) FILTER (WHERE c.cease_contact IS NULL) > 0 THEN NULL ELSE FALSE END AS cease_contact,
            max(c.cease_contact_effective_date) AS cease_contact_effective_date,
            CASE WHEN count(*) FILTER (WHERE c.internal_do_not_call) > 0 THEN TRUE
                 WHEN count(*) FILTER (WHERE c.internal_do_not_call IS NULL) > 0 THEN NULL ELSE FALSE END AS internal_do_not_call,
            CASE WHEN count(*) FILTER (WHERE c.deceased) > 0 THEN TRUE
                 WHEN count(*) FILTER (WHERE c.deceased IS NULL) > 0 THEN NULL ELSE FALSE END AS deceased,
            max(c.deceased_effective_date) AS deceased_effective_date,
            CASE WHEN count(*) FILTER (WHERE c.bankruptcy) > 0 THEN TRUE
                 WHEN count(*) FILTER (WHERE c.bankruptcy IS NULL) > 0 THEN NULL ELSE FALSE END AS bankruptcy,
            max(c.insolvency_effective_date) AS bankruptcy_effective_date,
            CASE WHEN count(*) FILTER (WHERE c.consumer_proposal) > 0 THEN TRUE
                 WHEN count(*) FILTER (WHERE c.consumer_proposal IS NULL) > 0 THEN NULL ELSE FALSE END AS consumer_proposal,
            max(c.insolvency_effective_date) AS consumer_proposal_effective_date,
            CASE WHEN count(*) FILTER (WHERE c.national_dncl_telemarketing_only) > 0 THEN TRUE
                 WHEN count(*) FILTER (WHERE c.national_dncl_telemarketing_only IS NULL) > 0 THEN NULL ELSE FALSE END AS national_dncl_telemarketing_only,
            CASE WHEN count(*) FILTER (WHERE c.casl_email_marketing_consent) > 0 THEN TRUE
                 WHEN count(*) FILTER (WHERE c.casl_email_marketing_consent IS NULL) > 0 THEN NULL ELSE FALSE END AS casl_email_marketing_consent,
            max(c.casl_email_marketing_consent_effective_date) AS casl_email_marketing_consent_effective_date
          FROM identity.crm_member m
          JOIN silver.customers c USING (crm_customer_id)
          GROUP BY 1
        ),
        systems AS (
          SELECT g.golden_id, string_agg(DISTINCT p.source_system, '|' ORDER BY p.source_system) AS product_systems,
                 count(DISTINCT p.source_system || ':' || p.src_customer_ref) AS n_product_keys
          FROM (
            SELECT source_system, src_customer_ref, cluster_id
            FROM identity.person_decision
            WHERE decision = 'safe_bridge'
            UNION ALL
            SELECT source_system, src_customer_ref, cluster_id
            FROM identity.exact_decision
            WHERE outcome = 'auto'
          ) p
          JOIN identity.golden g ON g.cluster_id = p.cluster_id
          GROUP BY 1
        ),
        crm_counts AS (
          SELECT cluster_id,
                 count(*) AS n_crm_records,
                 string_agg(DISTINCT method, '|' ORDER BY method) AS link_methods
          FROM identity.crm_member
          GROUP BY 1
        ),
        case_counts AS (
          SELECT golden_id, count(*) AS n_cases_total
          FROM identity.case_linked
          GROUP BY 1
        ),
        open_cases AS (
          SELECT * FROM identity.case_linked WHERE outcome IS NULL
        ),
        case_sum AS (
          SELECT
            golden_id,
            count(*) AS n_open_cases,
            array_to_string(list_slice(list(case_id ORDER BY case_id), 1, 20), '|') AS open_case_ids_top20,
            count(*) > 20 AS open_case_ids_truncated,
            sum(overdue_cad) AS open_case_overdue_cad,
            nullif(concat_ws('|',
              CASE WHEN count(*) FILTER (WHERE insolvency_hold) > 0 THEN 'insolvency' END,
              CASE WHEN count(*) FILTER (WHERE deceased_hold) > 0 THEN 'deceased' END
            ), '') AS open_hold_statuses,
            arg_max(case_id, (coalesce(dpd, -1), coalesce(overdue_cad, 0), case_id)) AS worst_open_case_id
          FROM open_cases
          GROUP BY 1
        )
        SELECT
          g.golden_id,
          DATE '{as_of}' AS as_of_date,
          '{PREVIEW_RELEASE}' AS release_id,
          g.identity_status,
          coalesce(cc.n_crm_records, 0) AS n_crm_records,
          CASE WHEN g.identity_status = 'crm_anchored'
            THEN 'CRM' || coalesce('|' || s.product_systems, '')
            ELSE g.alt_system END AS source_systems,
          coalesce(cc.n_crm_records, 0) + coalesce(s.n_product_keys, CASE WHEN g.identity_status = 'crm_anchored' THEN 0 ELSE 1 END) AS n_source_keys,
          CASE WHEN g.identity_status = 'crm_anchored'
            THEN cc.link_methods || CASE WHEN s.golden_id IS NULL THEN '' ELSE '|account_bridge' END
            ELSE g.alt_method END AS link_methods,
          CASE WHEN g.identity_status = 'crm_anchored' THEN 'deterministic_agreement' ELSE g.alt_confidence END AS link_evidence_classes,
          coalesce(nullif(trim(concat_ws(' ', anchor.first_name, anchor.last_name)), ''), g.alt_name) AS legal_name,
          coalesce(anchor.date_of_birth, g.alt_dob) AS date_of_birth,
          anchor.province_code,
          anchor.time_zone,
          CASE WHEN anchor.time_zone IS NULL THEN 'unknown' ELSE 'known' END AS time_zone_status,
          anchor.preferred_language,
          stops.cease_contact,
          stops.cease_contact_effective_date,
          stops.internal_do_not_call,
          NULL::DATE AS internal_do_not_call_effective_date,
          stops.deceased,
          stops.deceased_effective_date,
          stops.bankruptcy,
          stops.bankruptcy_effective_date,
          stops.consumer_proposal,
          stops.consumer_proposal_effective_date,
          stops.national_dncl_telemarketing_only,
          NULL::DATE AS national_dncl_telemarketing_only_effective_date,
          stops.casl_email_marketing_consent,
          stops.casl_email_marketing_consent_effective_date,
          coalesce(acc.n_accounts, 0) AS n_accounts,
          coalesce(acc.n_open_accounts, 0) AS n_open_accounts,
          coalesce(acc.n_card, 0) AS n_card,
          coalesce(acc.n_loan, 0) AS n_loan,
          coalesce(acc.n_deposit, 0) AS n_deposit,
          acc.max_dpd_primary_all,
          acc.max_dpd_primary_open,
          coalesce(acc.n_accounts_dpd_unknown, 0) AS n_accounts_dpd_unknown,
          acc.past_due_cad, acc.past_due_usd, acc.balance_owed_cad, acc.balance_owed_usd,
          acc.deposits_held_cad, acc.deposits_held_usd, acc.overdraft_drawn_cad, acc.overdraft_drawn_usd,
          coalesce(acc.past_due_cad_eligible_count, 0) AS past_due_cad_eligible_count,
          coalesce(acc.past_due_cad_known_count, 0) AS past_due_cad_known_count,
          coalesce(acc.past_due_cad_eligible_count, 0) - coalesce(acc.past_due_cad_known_count, 0) AS past_due_cad_unknown_count,
          CASE WHEN coalesce(acc.past_due_cad_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.past_due_cad_known_count, 0) = acc.past_due_cad_eligible_count THEN 'complete'
               ELSE 'partial' END AS past_due_cad_coverage_status,
          coalesce(acc.past_due_usd_eligible_count, 0) AS past_due_usd_eligible_count,
          coalesce(acc.past_due_usd_known_count, 0) AS past_due_usd_known_count,
          coalesce(acc.past_due_usd_eligible_count, 0) - coalesce(acc.past_due_usd_known_count, 0) AS past_due_usd_unknown_count,
          CASE WHEN coalesce(acc.past_due_usd_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.past_due_usd_known_count, 0) = acc.past_due_usd_eligible_count THEN 'complete'
               ELSE 'partial' END AS past_due_usd_coverage_status,
          coalesce(acc.balance_owed_cad_eligible_count, 0) AS balance_owed_cad_eligible_count,
          coalesce(acc.balance_owed_cad_known_count, 0) AS balance_owed_cad_known_count,
          coalesce(acc.balance_owed_cad_eligible_count, 0) - coalesce(acc.balance_owed_cad_known_count, 0) AS balance_owed_cad_unknown_count,
          CASE WHEN coalesce(acc.balance_owed_cad_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.balance_owed_cad_known_count, 0) = acc.balance_owed_cad_eligible_count THEN 'complete'
               ELSE 'partial' END AS balance_owed_cad_coverage_status,
          coalesce(acc.balance_owed_usd_eligible_count, 0) AS balance_owed_usd_eligible_count,
          coalesce(acc.balance_owed_usd_known_count, 0) AS balance_owed_usd_known_count,
          coalesce(acc.balance_owed_usd_eligible_count, 0) - coalesce(acc.balance_owed_usd_known_count, 0) AS balance_owed_usd_unknown_count,
          CASE WHEN coalesce(acc.balance_owed_usd_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.balance_owed_usd_known_count, 0) = acc.balance_owed_usd_eligible_count THEN 'complete'
               ELSE 'partial' END AS balance_owed_usd_coverage_status,
          coalesce(acc.deposits_held_cad_eligible_count, 0) AS deposits_held_cad_eligible_count,
          coalesce(acc.deposits_held_cad_known_count, 0) AS deposits_held_cad_known_count,
          coalesce(acc.deposits_held_cad_eligible_count, 0) - coalesce(acc.deposits_held_cad_known_count, 0) AS deposits_held_cad_unknown_count,
          CASE WHEN coalesce(acc.deposits_held_cad_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.deposits_held_cad_known_count, 0) = acc.deposits_held_cad_eligible_count THEN 'complete'
               ELSE 'partial' END AS deposits_held_cad_coverage_status,
          coalesce(acc.deposits_held_usd_eligible_count, 0) AS deposits_held_usd_eligible_count,
          coalesce(acc.deposits_held_usd_known_count, 0) AS deposits_held_usd_known_count,
          coalesce(acc.deposits_held_usd_eligible_count, 0) - coalesce(acc.deposits_held_usd_known_count, 0) AS deposits_held_usd_unknown_count,
          CASE WHEN coalesce(acc.deposits_held_usd_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.deposits_held_usd_known_count, 0) = acc.deposits_held_usd_eligible_count THEN 'complete'
               ELSE 'partial' END AS deposits_held_usd_coverage_status,
          coalesce(acc.overdraft_drawn_cad_eligible_count, 0) AS overdraft_drawn_cad_eligible_count,
          coalesce(acc.overdraft_drawn_cad_known_count, 0) AS overdraft_drawn_cad_known_count,
          coalesce(acc.overdraft_drawn_cad_eligible_count, 0) - coalesce(acc.overdraft_drawn_cad_known_count, 0) AS overdraft_drawn_cad_unknown_count,
          CASE WHEN coalesce(acc.overdraft_drawn_cad_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.overdraft_drawn_cad_known_count, 0) = acc.overdraft_drawn_cad_eligible_count THEN 'complete'
               ELSE 'partial' END AS overdraft_drawn_cad_coverage_status,
          coalesce(acc.overdraft_drawn_usd_eligible_count, 0) AS overdraft_drawn_usd_eligible_count,
          coalesce(acc.overdraft_drawn_usd_known_count, 0) AS overdraft_drawn_usd_known_count,
          coalesce(acc.overdraft_drawn_usd_eligible_count, 0) - coalesce(acc.overdraft_drawn_usd_known_count, 0) AS overdraft_drawn_usd_unknown_count,
          CASE WHEN coalesce(acc.overdraft_drawn_usd_eligible_count, 0) = 0 THEN 'unknown'
               WHEN coalesce(acc.overdraft_drawn_usd_known_count, 0) = acc.overdraft_drawn_usd_eligible_count THEN 'complete'
               ELSE 'partial' END AS overdraft_drawn_usd_coverage_status,
          coalesce(sec.n_joint_holder_roles, 0) AS n_joint_holder_roles,
          coalesce(sec.n_co_borrower_roles, 0) AS n_co_borrower_roles,
          sec.secondary_past_due_cad, sec.secondary_past_due_usd,
          sec.secondary_balance_owed_cad, sec.secondary_balance_owed_usd,
          coalesce(cs.n_open_cases, 0) > 0 AS has_open_case,
          coalesce(cs.n_open_cases, 0) AS n_open_cases,
          coalesce(cct.n_cases_total, 0) AS n_cases_total,
          cs.open_case_ids_top20,
          coalesce(cs.open_case_ids_truncated, FALSE) AS open_case_ids_truncated,
          cs.worst_open_case_id,
          worst.dpd AS worst_open_case_dpd,
          worst.bucket_stored AS worst_open_bucket_stored,
          worst.bucket_recomputed AS worst_open_bucket_recomputed,
          cs.open_case_overdue_cad,
          NULL::DECIMAL(20,2) AS open_case_overdue_usd,
          cs.open_hold_statuses,
          worst.queue AS representative_case_queue,
          worst.treatment AS representative_case_treatment,
          coalesce(ct.attempts_7d, 0) AS attempts_7d,
          coalesce(ct.attempts_30d, 0) AS attempts_30d,
          coalesce(ct.rpc_30d, 0) AS rpc_30d,
          ct.last_attempt_ts,
          ct.last_rpc_ts,
          coalesce(ct.n_hour_repaired, 0) AS n_hour_repaired,
          coalesce(ct.n_sms_telemetry_conflict, 0) AS n_sms_telemetry_conflict,
          coalesce(pr.n_open_ptp, 0) AS n_open_ptp,
          pr.open_ptp_ids_top20,
          coalesce(pr.open_ptp_ids_truncated, FALSE) AS open_ptp_ids_truncated,
          coalesce(pr.ptp_kept_12m, 0) AS ptp_kept_12m,
          coalesce(pr.ptp_partially_kept_12m, 0) AS ptp_partially_kept_12m,
          coalesce(pr.ptp_broken_12m, 0) AS ptp_broken_12m,
          coalesce(off.n_active_plans, 0) AS n_active_plans,
          off.active_plan_ids_top20,
          coalesce(off.active_plan_ids_truncated, FALSE) AS active_plan_ids_truncated,
          off.representative_plan_id,
          off.representative_plan_program_id,
          off.representative_plan_program_version,
          off.representative_plan_status,
          coalesce(bu.bureau_status, 'missing') AS bureau_status,
          bu.bureau_score,
          bu.bureau_score_scale,
          bu.pull_date AS bureau_pull_date,
          bu.bureau_dfi0812_flag,
          'unknown' AS income_status,
          NULL::INTEGER AS salary_months_12m,
          NULL::INTEGER AS salary_gap_months_12m,
          NULL::DATE AS last_salary_credit_date,
          NULL::VARCHAR AS dq_flags_top20,
          FALSE AS dq_flags_truncated,
          coalesce(qe.n_quarantined_events, 0) AS n_quarantined_events,
          coalesce(rv.n_review_events, 0) AS n_review_events,
          'identity_map:' || g.golden_id AS lineage_ref,
          'c360:cease_contact,internal_do_not_call,deceased,bankruptcy,consumer_proposal,national_dncl_telemarketing_only' AS contact_constraint_ref,
          '{IDENTITY_RULE_VERSION}' AS identity_rule_version,
          'preview-current-book' AS context_version
        FROM (
          SELECT golden_id, cluster_id, 'crm_anchored' AS identity_status,
                 NULL::VARCHAR AS alt_name, NULL::DATE AS alt_dob,
                 NULL::VARCHAR AS alt_method, NULL::VARCHAR AS alt_confidence,
                 NULL::VARCHAR AS alt_system
          FROM identity.golden
          UNION ALL
          SELECT golden_id, NULL::VARCHAR, identity_status, legal_name, date_of_birth,
                 method, confidence_kind, source_system
          FROM identity.provisional
        ) g
        LEFT JOIN silver.customers anchor ON anchor.crm_customer_id = g.cluster_id
        LEFT JOIN crm_counts cc ON cc.cluster_id = g.cluster_id
        LEFT JOIN stops ON stops.cluster_id = g.cluster_id
        LEFT JOIN case_counts cct ON cct.golden_id = g.golden_id
        LEFT JOIN account_sum acc ON acc.golden_id = g.golden_id
        LEFT JOIN secondary sec ON sec.golden_id = g.golden_id
        LEFT JOIN systems s ON s.golden_id = g.golden_id
        LEFT JOIN case_sum cs ON cs.golden_id = g.golden_id
        LEFT JOIN identity.case_linked worst
          ON worst.golden_id = g.golden_id AND worst.case_id = cs.worst_open_case_id
        LEFT JOIN identity.contact_sum ct ON ct.golden_id = g.golden_id
        LEFT JOIN identity.promise_sum pr ON pr.golden_id = g.golden_id
        LEFT JOIN identity.offer_customer off ON off.golden_id = g.golden_id
        LEFT JOIN identity.review_event_sum rv ON rv.golden_id = g.golden_id
        LEFT JOIN identity.quarantine_event_sum qe ON qe.golden_id = g.golden_id
        LEFT JOIN identity.bureau_current bu ON bu.golden_id = g.golden_id
        """
    )
    mismatch = con.execute(
        """
        SELECT count(*) FROM (
          SELECT column_name FROM (DESCRIBE gold.c360_customer)
        ) d
        """
    ).fetchone()[0]
    expected = len(schema_catalog()["c360_customer"])
    if mismatch != expected:
        raise RuntimeError(f"c360 preview has {mismatch} columns, contract has {expected}")


def _export(con: duckdb.DuckDBPyConnection, destination: Path, as_of: str) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.identity_map AS
        SELECT
          'CRM' AS source_system,
          m.crm_customer_id AS source_key,
          g.golden_id,
          m.method,
          'deterministic_agreement' AS confidence_kind,
          m.method AS fields_agreed,
          NULL::VARCHAR AS fields_missing,
          '{IDENTITY_RULE_VERSION}' AS rule_version,
          'decision-v4.0' AS decision_version,
          NULL::TIMESTAMP AS valid_from,
          NULL::TIMESTAMP AS valid_to,
          NULL::TIMESTAMP AS known_from,
          NULL::TIMESTAMP AS known_to,
          'current_reconstruction' AS observation_time_status,
          '{PREVIEW_RELEASE}' AS release_id
        FROM identity.crm_member m
        JOIN identity.golden g USING (cluster_id)
        UNION ALL
        SELECT
          p.source_system, p.src_customer_ref, g.golden_id, 'account_bridge',
          'deterministic_agreement', 'account_observation', NULL,
          '{IDENTITY_RULE_VERSION}', 'decision-v4.0',
          NULL, NULL, NULL, NULL, 'current_reconstruction', '{PREVIEW_RELEASE}'
        FROM identity.person_decision p
        JOIN identity.golden g USING (cluster_id)
        WHERE p.decision = 'safe_bridge'
        UNION ALL
        SELECT
          d.source_system, d.src_customer_ref, d.golden_id, coalesce(d.method, d.outcome), d.confidence_kind,
          d.fields_agreed, d.fields_missing,
          '{IDENTITY_RULE_VERSION}', 'decision-v4.0',
          NULL, NULL, NULL, NULL, 'current_reconstruction', '{PREVIEW_RELEASE}'
        FROM identity.exact_decision d
        WHERE d.golden_id IS NOT NULL
        UNION ALL
        SELECT
          'BUREAU', b.cif, b.golden_id, 'cif_exact', 'deterministic_agreement', 'cif', NULL,
          '{IDENTITY_RULE_VERSION}', 'decision-v4.0',
          NULL, NULL, NULL, NULL, 'current_reconstruction', '{PREVIEW_RELEASE}'
        FROM identity.bureau_current b
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.golden_person AS
        SELECT g.golden_id, 'crm_anchored' AS identity_status,
               nullif(trim(concat_ws(' ', c.first_name, c.last_name)), '') AS legal_name,
               c.date_of_birth, c.province_code,
               DATE '{as_of}' AS as_of_date,
               '{IDENTITY_RULE_VERSION}' AS identity_rule_version,
               '{PREVIEW_RELEASE}' AS release_id
        FROM identity.golden g
        JOIN silver.customers c ON c.crm_customer_id = g.cluster_id
        UNION ALL
        SELECT p.golden_id, p.identity_status, p.legal_name, p.date_of_birth, NULL,
               DATE '{as_of}', '{IDENTITY_RULE_VERSION}', '{PREVIEW_RELEASE}'
        FROM identity.provisional p
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.account_registry AS
        SELECT account_key, family, source_system, currency, is_open, dpd, dpd_applicable,
               past_due, balance_owed, balance_held, overdraft_drawn, '{PREVIEW_RELEASE}' AS release_id
        FROM silver.account
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.person_account_role AS
        SELECT golden_id, account_key, role,
               NULL::TIMESTAMP AS valid_from, NULL::TIMESTAMP AS valid_to,
               DATE '{as_of}' AS evidence_date,
               NULL::TIMESTAMP AS known_from, NULL::TIMESTAMP AS known_to,
               'current_only' AS interval_status,
               '{PREVIEW_RELEASE}' AS release_id
        FROM (
          SELECT golden_id, account_key, role FROM identity.primary_edge
          UNION ALL
          SELECT golden_id, account_key, role FROM identity.secondary_edge
        )
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE gold.case_registry AS
        SELECT case_id, golden_id, outcome, case_status, overdue_cad,
               NULL::DECIMAL(20,2) AS overdue_usd, exposure_cad, NULL::DECIMAL(20,2) AS exposure_usd,
               dpd, bucket_stored,
               nullif(concat_ws('|',
                 CASE WHEN insolvency_hold THEN 'insolvency' END,
                 CASE WHEN deceased_hold THEN 'deceased' END
               ), '') AS hold_status,
               queue, treatment,
               '{PREVIEW_RELEASE}' AS release_id
        FROM identity.case_linked
        """
    )
    _refresh_event_gold(con)
    con.execute("CREATE OR REPLACE TABLE gold.unmatched AS SELECT * FROM identity.bureau_unmatched")
    exports = {
        "c360_customer": "gold.c360_customer",
        "identity_map": "gold.identity_map",
        "golden_person": "gold.golden_person",
        "account_registry": "gold.account_registry",
        "person_account_role": "gold.person_account_role",
        "case_registry": "gold.case_registry",
        "review_queue": "gold.review_queue",
        "contact_event": "gold.contact_event",
        "promise_event": "gold.promise_event",
        "note_ref": "gold.note_ref",
        "transcript_ref": "gold.transcript_ref",
        "unmatched": "gold.unmatched",
    }
    catalog = schema_catalog()
    for name, table in exports.items():
        described = [row[0] for row in con.execute(f"DESCRIBE {table}").fetchall()]
        expected = [column["name"] for column in catalog[name]]
        if described != expected:
            raise RuntimeError(f"{name} columns {described} do not match the contract")
        path = str(destination / f"{name}.parquet").replace("\\", "/")
        con.execute(f"COPY {table} TO '{path}' (FORMAT PARQUET)")
    sample = destination / "sample"
    sample.mkdir(exist_ok=True)
    sample_path = str(sample / "c360_customer.parquet").replace("\\", "/")
    con.execute(
        f"""
        COPY (
          SELECT * FROM gold.c360_customer ORDER BY golden_id LIMIT 2000
        ) TO '{sample_path}' (FORMAT PARQUET)
        """
    )
    counts = {
        row[0]: int(row[1])
        for row in con.execute(
            """
            SELECT decision, count(*) FROM identity.person_decision GROUP BY 1
            """
        ).fetchall()
    }
    repair_rows, repair_ids = con.execute(
        "SELECT count(*), count(DISTINCT raw_id) FROM identity.snapshot_id_repair"
    ).fetchone()
    card_balance = con.execute(
        """
        SELECT sum(balance_owed) FROM silver.account WHERE family = 'card' AND currency = 'CAD'
        """
    ).fetchone()[0]
    open_overdue = con.execute(
        "SELECT sum(overdue_cad) FROM identity.case_linked WHERE outcome IS NULL"
    ).fetchone()[0]
    case_orphans, case_still_out = con.execute(
        """
        SELECT
          (
            SELECT count(*) FROM collections_cases cs
            ANTI JOIN identity.crm_member m ON m.crm_customer_id = cs.coll_customer_ref
          ),
          (
            SELECT count(*) FROM collections_cases cs
            ANTI JOIN identity.case_linked cl ON cl.case_id = cs.case_id
          )
        """
    ).fetchone()
    products = []
    for name in exports:
        path = destination / f"{name}.parquet"
        products.append(
            {
                "name": name,
                "path": path.name,
                "rows": _rows(path),
                "schema": [
                    {"name": column["name"], "type": column["type"], "nullable": column["nullable"]}
                    for column in catalog[name]
                ],
            }
        )
    manifest = {
        "manifest_schema_version": "layer1-release-v4",
        "release_id": PREVIEW_RELEASE,
        "run_id": PREVIEW_RELEASE,
        "status": "preview",
        "as_of_date": as_of,
        "source": {"kind": "maple_collections_release", "population": "crm_exact_events_preview"},
        "versions": {"identity_rule_version": IDENTITY_RULE_VERSION},
        "products": products,
        "gate_A": False,
        "gate_B": {"historical_features_enabled": False, "certified_families": []},
        "capabilities": {"contact_scheduling_enabled": False, "historical_features_enabled": False},
        "limitations": [
            "CRM Golden IDs are unchanged. Exact phone and name rules added product people the bridge could not reach.",
            "Masked phone and postal-plus-year pairs are review items. They are not auto-links.",
            "Bridge conflicts stay in review. Case customer ids were repaired only when one observed CRM id was a single-character match.",
            "Bureau status is the latest deposit-CIF match. The source file has no DFI-0812 column, so that flag is null.",
            "Contact, promise, note, and transcript columns are filled. Income and account history columns are still empty.",
            "This is not the official CURRENT.json and Gate A has not passed.",
        ],
    }
    manifest_path = destination / "RELEASE.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    pointer = {
        "release_id": PREVIEW_RELEASE,
        "manifest_path": "RELEASE.json",
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "schemas": {name: catalog[name] for name in exports},
    }
    (destination / "CURRENT.json").write_text(json.dumps(pointer, indent=2) + "\n", encoding="utf-8")
    return {
        "preview_dir": str(destination),
        "c360_rows": products[0]["rows"],
        "bridge_decisions": counts,
        "snapshot_repairs": {"rows": int(repair_rows), "raw_ids": int(repair_ids)},
        "case_customer_ids_not_in_crm": int(case_orphans),
        "cases_still_unlinked": int(case_still_out),
        "case_customer_repairs": int(
            con.execute("SELECT count(*) FROM identity.case_customer_repair").fetchone()[0]
        ),
        "card_balance_cad": str(card_balance),
        "linked_open_case_overdue_cad": str(open_overdue),
        "exact_rules": {
            row[0]: int(row[1])
            for row in con.execute("SELECT outcome, count(*) FROM identity.exact_decision GROUP BY 1").fetchall()
        },
        "holdout_agreement": [
            {
                "source_system": row[0],
                "people": int(row[1]),
                "auto_links": int(row[2]),
                "agreed": int(row[3]),
                "disagreed": int(row[4]),
            }
            for row in con.execute(
                """
                SELECT source_system, count(*),
                       count(*) FILTER (WHERE exact_cluster IS NOT NULL),
                       count(*) FILTER (WHERE exact_cluster = bridge_cluster),
                       count(*) FILTER (WHERE exact_cluster IS NOT NULL AND exact_cluster <> bridge_cluster)
                FROM identity.holdout_exact
                GROUP BY 1
                ORDER BY 1
                """
            ).fetchall()
        ],
        "sample_rows": 2000,
    }


def _rows(path: Path) -> int:
    con = duckdb.connect()
    try:
        return int(con.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0])
    finally:
        con.close()
