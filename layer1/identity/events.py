"""Case-id repair, then contacts, promises, notes, and transcripts on the same Golden IDs.

System rows are not attempts. SMS link-paid flags are telemetry, not ledger payments.
"""

from __future__ import annotations

import duckdb

from layer1.config import IDENTITY_RULE_VERSION
from layer1.transforms import observed_crm_on_or_before, repair_case_customers, repair_contact_cases

PREVIEW_RELEASE = "preview-current-book-v4"
_CHANNEL_CUTOVER = "2026-09-26"


def prepare_repairs(con: duckdb.DuckDBPyConnection) -> dict:
    print("current-book: case repair", flush=True)
    con.execute("SET preserve_insertion_order=false")
    con.execute(
        """
        CREATE OR REPLACE TABLE silver.case_account AS
        WITH base AS (
          SELECT
            case_id,
            nullif(trim(coll_customer_ref), '') AS coll_customer_ref,
            try_cast(nullif(trim(case_open_date), '') AS DATE) AS case_open_date,
            nullif(trim(account_ids), '') AS account_ids,
            nullif(trim(primary_account_id), '') AS primary_account_id
          FROM collections_cases
        ),
        listed AS (
          SELECT case_id, coll_customer_ref, case_open_date, account_id
          FROM (
            SELECT
              case_id, coll_customer_ref, case_open_date,
              unnest(
                CASE
                  WHEN account_ids LIKE '[%' THEN try(from_json(account_ids, '["VARCHAR"]'))
                  WHEN position(';' IN account_ids) > 0 THEN string_split(account_ids, ';')
                  WHEN account_ids IS NOT NULL THEN [account_ids]
                  ELSE CAST([] AS VARCHAR[])
                END
              ) AS account_id
            FROM base
          )
          UNION
          SELECT case_id, coll_customer_ref, case_open_date, primary_account_id
          FROM base
          WHERE primary_account_id IS NOT NULL
        )
        SELECT DISTINCT case_id, coll_customer_ref, case_open_date, nullif(trim(account_id), '') AS account_id
        FROM listed
        WHERE nullif(trim(account_id), '') IS NOT NULL
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE silver.collections_cases AS
        SELECT
          case_id,
          nullif(trim(coll_customer_ref), '') AS coll_customer_ref,
          try_cast(nullif(trim(case_open_date), '') AS DATE) AS case_open_date
        FROM collections_cases
        """
    )
    observed_crm_on_or_before(con)
    repair_case_customers(con)
    repaired = con.execute("SELECT count(*) FROM identity.case_customer_repair").fetchone()[0]
    print("current-book: case repairs", int(repaired), flush=True)
    return {"case_repairs": int(repaired)}


def apply_events(con: duckdb.DuckDBPyConnection, as_of: str) -> dict:
    print("current-book: contacts", flush=True)
    con.execute("SET preserve_insertion_order=false")
    _rpc_outcomes(con)
    _contact_repair_inputs(con)
    repair_contact_cases(con)
    _contacts(con, as_of)
    print("current-book: promises", flush=True)
    _promises(con, as_of)
    print("current-book: notes and transcripts", flush=True)
    _notes(con)
    _transcripts(con)
    print("current-book: case review and offers", flush=True)
    _case_review(con)
    _offers(con)
    _event_rollups(con)
    _assert_event_rules(con)
    counts = {
        "contacts": _count(con, "identity.contact_event"),
        "contact_review": _count(con, "identity.contact_review"),
        "contacts_without_golden": _count(con, "identity.contact_unlinked"),
        "promises": _count(con, "identity.promise_event"),
        "promise_review": _count(con, "identity.promise_review"),
        "notes": _count(con, "identity.note_ref"),
        "note_review": _count(con, "identity.note_review"),
        "note_unlinked": _count(con, "identity.note_unlinked"),
        "transcripts": _count(con, "identity.transcript_ref"),
        "transcript_review": _count(con, "identity.transcript_review"),
        "transcript_unlinked": _count(con, "identity.transcript_unlinked"),
        "case_review": _count(con, "identity.case_review"),
        "offer_review": _count(con, "identity.offer_review"),
        "active_plans": _count(con, "identity.offer_active"),
        "contact_repairs": _count(con, "identity.contact_case_repair"),
    }
    print("current-book: event counts", counts, flush=True)
    return counts


def _count(con: duckdb.DuckDBPyConnection, table: str) -> int:
    return int(con.execute(f"SELECT count(*) FROM {table}").fetchone()[0])


def _contact_repair_inputs(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE silver.contact_history AS
        SELECT
          contact_id,
          case_id,
          nullif(trim(crm_customer_id), '') AS crm_customer_id,
          coalesce(
            try_cast(nullif(trim(contact_ts_local), '') AS TIMESTAMP),
            try_cast(nullif(trim(contact_ts_utc), '') AS TIMESTAMP)
          )::DATE AS event_date
        FROM contact_history
        """
    )


def _rpc_outcomes(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.rpc_outcome AS
        SELECT
          lower(trim(code)) AS outcome_code,
          json_extract_string(attributes_json, '$.counts_as_rpc') = 'true' AS counts_as_rpc
        FROM code_lookups
        WHERE lower(trim(code_type)) = 'outcome_code'
        """
    )


def _contacts(con: duckdb.DuckDBPyConnection, as_of: str) -> None:
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.contact_classified AS
        WITH raw AS (
          SELECT
            ch.contact_id,
            coalesce(r.repaired_case_id, nullif(trim(ch.case_id), '')) AS case_id,
            cl.golden_id AS case_golden,
            g.golden_id AS person_golden,
            lower(nullif(trim(ch.direction), '')) AS direction_norm,
            lower(nullif(trim(ch.outcome_code), '')) AS outcome_code,
            coalesce(
              try_cast(nullif(trim(ch.contact_ts_local), '') AS TIMESTAMP),
              try_cast(nullif(trim(ch.contact_ts_utc), '') AS TIMESTAMP)
            ) AS event_ts,
            nullif(trim(ch.system_event_type), '') IS NOT NULL
              OR lower(trim(coalesce(ch.direction, ''))) = 'internal'
              OR lower(trim(coalesce(ch.channel, ''))) = 'system' AS is_system,
            CASE
              WHEN try_cast(nullif(trim(ch.contact_ts_local), '') AS TIMESTAMP) >= TIMESTAMP '{_CHANNEL_CUTOVER}'
               AND nullif(trim(ch.channel_v2), '') IS NOT NULL THEN lower(trim(ch.channel_v2))
              WHEN nullif(trim(ch.channel), '') IS NOT NULL THEN lower(trim(ch.channel))
              ELSE lower(nullif(trim(ch.channel_v2), ''))
            END AS channel_clean,
            try_cast(nullif(trim(ch.contact_hour_local), '') AS INTEGER) AS hour_stored,
            hour(try_cast(nullif(trim(ch.contact_ts_local), '') AS TIMESTAMP)) AS hour_from_ts,
            CASE lower(trim(coalesce(ch.link_payment_flag, '')))
              WHEN 'true' THEN TRUE WHEN '1' THEN TRUE ELSE FALSE END AS link_payment,
            rpc.counts_as_rpc
          FROM contact_history ch
          LEFT JOIN identity.contact_case_repair r ON r.contact_id = ch.contact_id
          LEFT JOIN identity.case_linked cl
            ON cl.case_id = coalesce(r.repaired_case_id, nullif(trim(ch.case_id), ''))
          LEFT JOIN identity.crm_member m ON m.crm_customer_id = nullif(trim(ch.crm_customer_id), '')
          LEFT JOIN identity.golden g ON g.cluster_id = m.cluster_id
          LEFT JOIN identity.rpc_outcome rpc ON rpc.outcome_code = lower(nullif(trim(ch.outcome_code), ''))
        )
        SELECT
          contact_id,
          case_id,
          case_golden,
          person_golden,
          direction_norm,
          outcome_code,
          event_ts,
          is_system,
          channel_clean,
          hour_stored,
          hour_from_ts,
          CASE
            WHEN is_system THEN FALSE
            WHEN direction_norm = 'inbound' THEN FALSE
            WHEN direction_norm = 'outbound' THEN TRUE
            ELSE NULL
          END AS is_attempt,
          CASE
            WHEN is_system OR direction_norm IS DISTINCT FROM 'outbound' THEN FALSE
            WHEN counts_as_rpc IS NULL THEN NULL
            ELSE counts_as_rpc
          END AS is_rpc,
          coalesce(link_payment AND channel_clean = 'sms', FALSE) AS sms_telemetry_conflict,
          CASE
            WHEN case_golden IS NOT NULL AND person_golden IS NOT NULL AND case_golden <> person_golden THEN 'review'
            WHEN coalesce(person_golden, case_golden) IS NOT NULL THEN 'attached'
            ELSE 'unlinked'
          END AS disposition
        FROM raw
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.contact_event AS
        SELECT
          contact_id AS event_id,
          coalesce(person_golden, case_golden) AS golden_id,
          case_id,
          event_ts,
          is_attempt,
          is_rpc,
          is_system,
          channel_clean,
          hour_from_ts AS contact_hour_from_ts,
          hour_stored IS NOT NULL AND hour_from_ts IS NOT NULL AND hour_stored <> hour_from_ts AS hour_disagreement,
          sms_telemetry_conflict,
          direction_norm,
          outcome_code,
          '{PREVIEW_RELEASE}' AS release_id
        FROM identity.contact_classified
        WHERE disposition = 'attached'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.contact_review AS
        SELECT contact_id, person_golden AS person_golden_id, '{PREVIEW_RELEASE}' AS release_id
        FROM identity.contact_classified
        WHERE disposition = 'review'
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.contact_unlinked AS
        SELECT contact_id
        FROM identity.contact_classified
        WHERE disposition = 'unlinked'
        """
    )
    duplicate = con.execute(
        """
        SELECT count(*) FROM (
          SELECT event_id FROM identity.contact_event GROUP BY 1 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    if duplicate:
        raise RuntimeError(f"{duplicate} duplicate contact events")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.contact_sum AS
        SELECT
          golden_id,
          count(*) FILTER (
            WHERE is_attempt AND event_ts >= TIMESTAMP '2026-09-22' AND event_ts < TIMESTAMP '2026-09-29'
          ) AS attempts_7d,
          count(*) FILTER (
            WHERE is_attempt AND event_ts >= TIMESTAMP '2026-08-30' AND event_ts < TIMESTAMP '2026-09-29'
          ) AS attempts_30d,
          count(*) FILTER (
            WHERE is_rpc AND event_ts >= TIMESTAMP '2026-08-30' AND event_ts < TIMESTAMP '2026-09-29'
          ) AS rpc_30d,
          max(event_ts) FILTER (WHERE is_attempt AND event_ts < TIMESTAMP '{as_of} 23:59:59') AS last_attempt_ts,
          max(event_ts) FILTER (WHERE is_rpc AND event_ts < TIMESTAMP '{as_of} 23:59:59') AS last_rpc_ts,
          count(*) FILTER (WHERE hour_disagreement) AS n_hour_repaired,
          count(*) FILTER (WHERE sms_telemetry_conflict) AS n_sms_telemetry_conflict
        FROM identity.contact_event
        GROUP BY golden_id
        """
    )


def _promises(con: duckdb.DuckDBPyConnection, as_of: str) -> None:
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.promise_classified AS
        SELECT
          p.ptp_id AS promise_id,
          cl.golden_id AS case_golden,
          g.golden_id AS person_golden,
          nullif(trim(p.case_id), '') AS case_id,
          lower(nullif(trim(p.ptp_status), '')) AS status,
          try_cast(p.ptp_created_ts AS DATE) AS created_date,
          CASE
            WHEN lower(nullif(trim(p.ptp_status), '')) = 'open' THEN NULL
            ELSE coalesce(try_cast(nullif(trim(p.paid_date), '') AS DATE), try_cast(p.status_ts AS DATE))
          END AS resolution_date,
          CASE
            WHEN lower(nullif(trim(p.ptp_status), '')) IS NULL THEN 'unlinked'
            WHEN cl.golden_id IS NOT NULL AND g.golden_id IS NOT NULL AND cl.golden_id <> g.golden_id THEN 'review'
            WHEN coalesce(g.golden_id, cl.golden_id) IS NOT NULL THEN 'attached'
            ELSE 'unlinked'
          END AS disposition
        FROM promises_to_pay p
        LEFT JOIN identity.case_linked cl ON cl.case_id = nullif(trim(p.case_id), '')
        LEFT JOIN identity.crm_member m ON m.crm_customer_id = nullif(trim(p.crm_customer_id), '')
        LEFT JOIN identity.golden g ON g.cluster_id = m.cluster_id
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.promise_event AS
        SELECT
          promise_id,
          coalesce(person_golden, case_golden) AS golden_id,
          case_id,
          status,
          created_date,
          resolution_date,
          '{PREVIEW_RELEASE}' AS release_id
        FROM identity.promise_classified
        WHERE disposition = 'attached'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.promise_review AS
        SELECT promise_id, person_golden AS person_golden_id, '{PREVIEW_RELEASE}' AS release_id
        FROM identity.promise_classified
        WHERE disposition = 'review'
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.promise_unlinked AS
        SELECT promise_id
        FROM identity.promise_classified
        WHERE disposition = 'unlinked'
        """
    )
    duplicate = con.execute(
        """
        SELECT count(*) FROM (
          SELECT promise_id FROM identity.promise_event GROUP BY 1 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    if duplicate:
        raise RuntimeError(f"{duplicate} duplicate promises")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.promise_sum AS
        SELECT
          golden_id,
          count(*) FILTER (WHERE status = 'open' AND (created_date IS NULL OR created_date <= DATE '{as_of}')) AS n_open_ptp,
          array_to_string(list_slice(list(promise_id ORDER BY promise_id) FILTER (WHERE status = 'open'), 1, 20), '|') AS open_ptp_ids_top20,
          count(*) FILTER (WHERE status = 'open') > 20 AS open_ptp_ids_truncated,
          count(*) FILTER (
            WHERE status = 'kept' AND resolution_date >= DATE '2025-09-29' AND resolution_date < DATE '2026-09-29'
          ) AS ptp_kept_12m,
          count(*) FILTER (
            WHERE status = 'partially_kept' AND resolution_date >= DATE '2025-09-29' AND resolution_date < DATE '2026-09-29'
          ) AS ptp_partially_kept_12m,
          count(*) FILTER (
            WHERE status = 'broken' AND resolution_date >= DATE '2025-09-29' AND resolution_date < DATE '2026-09-29'
          ) AS ptp_broken_12m
        FROM identity.promise_event
        GROUP BY golden_id
        """
    )


def _notes(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.note_classified AS
        SELECT
          n.note_id,
          cl.golden_id AS case_golden,
          g.golden_id AS person_golden,
          try_cast(nullif(trim(n.note_ts), '') AS TIMESTAMP) AS note_ts,
          try_cast(nullif(trim(n.last_edited_ts), '') AS TIMESTAMP) AS last_edited_ts,
          CASE lower(coalesce(trim(n.redaction_status), ''))
            WHEN 'needs_review' THEN 'needs_review'
            WHEN 'auto_redacted' THEN 'redacted'
            ELSE 'available'
          END AS availability_status,
          CASE
            WHEN cl.golden_id IS NOT NULL AND g.golden_id IS NOT NULL AND cl.golden_id <> g.golden_id THEN 'review'
            WHEN coalesce(g.golden_id, cl.golden_id) IS NOT NULL THEN 'attached'
            ELSE 'unlinked'
          END AS disposition
        FROM agent_notes n
        LEFT JOIN identity.case_linked cl ON cl.case_id = nullif(trim(n.case_id), '')
        LEFT JOIN identity.crm_member m ON m.crm_customer_id = nullif(trim(n.crm_customer_id), '')
        LEFT JOIN identity.golden g ON g.cluster_id = m.cluster_id
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.note_ref AS
        SELECT
          note_id,
          coalesce(person_golden, case_golden) AS golden_id,
          note_ts,
          last_edited_ts,
          NULL::TIMESTAMP AS known_from,
          NULL::TIMESTAMP AS known_to,
          availability_status,
          '{PREVIEW_RELEASE}' AS release_id
        FROM identity.note_classified
        WHERE disposition = 'attached'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.note_review AS
        SELECT note_id, person_golden AS person_golden_id, '{PREVIEW_RELEASE}' AS release_id
        FROM identity.note_classified
        WHERE disposition = 'review'
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.note_unlinked AS
        SELECT note_id
        FROM identity.note_classified
        WHERE disposition = 'unlinked'
        """
    )


def _transcripts(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.transcript_classified AS
        SELECT
          t.transcript_id,
          cl.golden_id AS case_golden,
          g.golden_id AS person_golden,
          nullif(trim(t.case_id), '') AS case_id,
          CASE
            WHEN cl.golden_id IS NOT NULL AND g.golden_id IS NOT NULL AND cl.golden_id <> g.golden_id THEN 'review'
            WHEN coalesce(g.golden_id, cl.golden_id) IS NOT NULL THEN 'attached'
            ELSE 'unlinked'
          END AS disposition
        FROM call_transcripts t
        LEFT JOIN identity.case_linked cl ON cl.case_id = nullif(trim(t.case_id), '')
        LEFT JOIN identity.crm_member m ON m.crm_customer_id = nullif(trim(t.crm_customer_id), '')
        LEFT JOIN identity.golden g ON g.cluster_id = m.cluster_id
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.transcript_ref AS
        SELECT
          transcript_id,
          coalesce(person_golden, case_golden) AS golden_id,
          case_id,
          '{PREVIEW_RELEASE}' AS release_id
        FROM identity.transcript_classified
        WHERE disposition = 'attached'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.transcript_review AS
        SELECT transcript_id, person_golden AS person_golden_id, '{PREVIEW_RELEASE}' AS release_id
        FROM identity.transcript_classified
        WHERE disposition = 'review'
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.transcript_unlinked AS
        SELECT transcript_id
        FROM identity.transcript_classified
        WHERE disposition = 'unlinked'
        """
    )


def _case_review(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.case_review AS
        WITH candidates AS (
          SELECT j.case_id, j.observed_id AS repaired_id
          FROM identity.case_repair_joined j
          SEMI JOIN silver.customers c ON c.crm_customer_id = j.observed_id
          WHERE j.evidence_date <= j.case_open_date
            AND levenshtein(j.raw_id, j.observed_id) = 1
          GROUP BY 1, 2
        )
        SELECT case_id
        FROM candidates
        GROUP BY 1
        HAVING count(*) >= 2
        """
    )


def _offers(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.offer_classified AS
        WITH offered AS (
          SELECT
            nullif(trim(offer_id), '') AS offer_id,
            nullif(trim(case_id), '') AS case_id,
            nullif(trim(program_id), '') AS program_id,
            try_cast(nullif(trim(offer_ts), '') AS TIMESTAMP) AS offer_ts,
            lower(nullif(trim(plan_status), '')) AS plan_status,
            lower(nullif(trim(customer_response), '')) AS customer_response
          FROM offers
        ),
        matched AS (
          SELECT o.offer_id, h.version
          FROM offered o
          JOIN hardship_programs h ON h.program_id = o.program_id
          WHERE o.offer_ts IS NOT NULL
            AND cast(o.offer_ts AS DATE) >= try_cast(h.effective_from AS DATE)
            AND cast(o.offer_ts AS DATE) <= try_cast(h.effective_to AS DATE)
        ),
        version_count AS (
          SELECT offer_id, count(DISTINCT version) AS n_versions, min(version) AS version
          FROM matched
          GROUP BY 1
        )
        SELECT
          o.offer_id,
          o.case_id,
          o.program_id,
          o.offer_ts,
          o.plan_status,
          o.customer_response,
          cl.golden_id,
          v.version,
          coalesce(v.n_versions, 0) AS n_versions
        FROM offered o
        LEFT JOIN version_count v ON v.offer_id = o.offer_id
        LEFT JOIN identity.case_linked cl ON cl.case_id = o.case_id
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.offer_active AS
        SELECT offer_id, golden_id, program_id, version AS program_version, plan_status, offer_ts
        FROM identity.offer_classified
        WHERE n_versions = 1
          AND golden_id IS NOT NULL
          AND plan_status = 'active'
          AND customer_response = 'accepted'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.offer_review AS
        SELECT offer_id, golden_id AS person_golden_id, '{PREVIEW_RELEASE}' AS release_id
        FROM identity.offer_classified
        WHERE n_versions <> 1
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.offer_customer AS
        WITH representative AS (
          SELECT golden_id, offer_id, program_id, program_version, plan_status
          FROM identity.offer_active
          QUALIFY row_number() OVER (PARTITION BY golden_id ORDER BY offer_ts DESC, offer_id) = 1
        )
        SELECT
          a.golden_id,
          count(*) AS n_active_plans,
          array_to_string(list_slice(list(a.offer_id ORDER BY a.offer_id), 1, 20), '|') AS active_plan_ids_top20,
          count(*) > 20 AS active_plan_ids_truncated,
          any_value(r.offer_id) AS representative_plan_id,
          any_value(r.program_id) AS representative_plan_program_id,
          any_value(r.program_version) AS representative_plan_program_version,
          any_value(r.plan_status) AS representative_plan_status
        FROM identity.offer_active a
        JOIN representative r ON r.golden_id = a.golden_id
        GROUP BY a.golden_id
        """
    )


def _event_rollups(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.review_event_sum AS
        SELECT golden_id, count(*) AS n_review_events
        FROM (
          SELECT person_golden_id AS golden_id FROM identity.contact_review
          UNION ALL
          SELECT person_golden_id FROM identity.promise_review
          UNION ALL
          SELECT person_golden_id FROM identity.note_review
          UNION ALL
          SELECT person_golden_id FROM identity.transcript_review
          UNION ALL
          SELECT person_golden_id FROM identity.offer_review
        )
        WHERE golden_id IS NOT NULL
        GROUP BY 1
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.quarantine_event_sum AS
        SELECT CAST(NULL AS VARCHAR) AS golden_id, 0::BIGINT AS n_quarantined_events
        WHERE FALSE
        """
    )


def _assert_event_rules(con: duckdb.DuckDBPyConnection) -> None:
    checks = {
        "inbound attempts": """
            SELECT count(*) FROM identity.contact_event
            WHERE is_attempt AND direction_norm = 'inbound'
        """,
        "system attempts": """
            SELECT count(*) FROM identity.contact_event
            WHERE is_attempt AND is_system
        """,
        "rpc outside the outcome list": """
            SELECT count(*)
            FROM identity.contact_event e
            LEFT JOIN identity.rpc_outcome r ON r.outcome_code = e.outcome_code
            WHERE e.is_rpc AND coalesce(r.counts_as_rpc, FALSE) = FALSE
        """,
        "hour rollup": """
            SELECT (
              (SELECT coalesce(sum(n_hour_repaired), 0) FROM identity.contact_sum)
              <> (SELECT count(*) FROM identity.contact_event WHERE hour_disagreement)
            )::INT
        """,
        "sms rollup": """
            SELECT (
              (SELECT coalesce(sum(n_sms_telemetry_conflict), 0) FROM identity.contact_sum)
              <> (SELECT count(*) FROM identity.contact_event WHERE sms_telemetry_conflict)
            )::INT
        """,
        "contact disposition": """
            SELECT (
              (SELECT count(*) FROM contact_history)
              <> (SELECT count(*) FROM identity.contact_event)
               + (SELECT count(*) FROM identity.contact_review)
               + (SELECT count(*) FROM identity.contact_unlinked)
            )::INT
        """,
        "note disposition": """
            SELECT (
              (SELECT count(*) FROM agent_notes)
              <> (SELECT count(*) FROM identity.note_ref)
               + (SELECT count(*) FROM identity.note_review)
               + (SELECT count(*) FROM identity.note_unlinked)
            )::INT
        """,
        "transcript disposition": """
            SELECT (
              (SELECT count(*) FROM call_transcripts)
              <> (SELECT count(*) FROM identity.transcript_ref)
               + (SELECT count(*) FROM identity.transcript_review)
               + (SELECT count(*) FROM identity.transcript_unlinked)
            )::INT
        """,
        "promise disposition": """
            SELECT (
              (SELECT count(*) FROM promises_to_pay)
              <> (SELECT count(*) FROM identity.promise_event)
               + (SELECT count(*) FROM identity.promise_review)
               + (SELECT count(*) FROM identity.promise_unlinked)
            )::INT
        """,
    }
    for name, sql in checks.items():
        failed = con.execute(sql).fetchone()[0]
        if failed:
            raise RuntimeError(f"event rule failed: {name} ({failed})")
