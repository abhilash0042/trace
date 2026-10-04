"""Structured features. The saved parquet and the live card both call this."""

from __future__ import annotations

import re

from layer3.contracts import load_registry

AS_OF = "2026-09-28"
DEFINITION_VERSION = "feature_set_v1"
RELEASE_ID = "layer1-asof-2026-09-28-r2"

VALUE_COLUMNS = [row["name"] for row in load_registry()["features"]]
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_ALIAS = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def prior_break_predicate(alias: str, as_of: str, exclude_promise_id: str | None = None) -> str:
    """Broken promises resolved on or before as-of. The promise being decided is excluded.

    The Layer 2 exam rate on raw promises is a different population. The wait rule,
    the feature file, and the live-file selector all use this predicate.
    """
    if not _ALIAS.fullmatch(alias):
        raise ValueError(alias)
    if not _DATE.fullmatch(as_of):
        raise ValueError(as_of)
    excluded = ""
    if exclude_promise_id:
        safe = exclude_promise_id.replace("'", "''")
        excluded = f" AND {alias}.promise_id <> '{safe}'"
    return (
        f"{alias}.status = 'broken'"
        f" AND {alias}.resolution_date IS NOT NULL"
        f" AND {alias}.resolution_date <= DATE '{as_of}'"
        f"{excluded}"
    )


def feature_select(as_of: str, exclude_promise_id: str | None, *, only_golden_id: bool = False) -> str:
    """One SQL statement. Publish and the single-id call both use it.

    only_golden_id pushes the same bound id into the aggregates so opening one
    file does not recount the whole book. The caller still binds that id.
    """
    breaks = prior_break_predicate("p", as_of, exclude_promise_id)
    names = ", ".join(f"v.{name}" for name in VALUE_COLUMNS)
    coverage = ", ".join(f"v.{name}_coverage" for name in VALUE_COLUMNS)
    one_promise = " AND p.golden_id = ?" if only_golden_id else ""
    one_case = " AND golden_id = ?" if only_golden_id else ""
    one_customer = " WHERE c.golden_id = ?" if only_golden_id else ""
    return f"""
    WITH breaks AS (
      SELECT p.golden_id, count(*) AS promise_break_count_prior
      FROM gold.promise_event p
      WHERE {breaks}{one_promise}
      GROUP BY 1
    ),
    opens AS (
      SELECT golden_id, count(*) AS n_open_cases_from_registry
      FROM gold.case_registry
      WHERE (outcome IS NULL OR outcome = ''){one_case}
      GROUP BY 1
    ),
    v AS (
      SELECT
        c.golden_id,
        c.max_dpd_primary_open AS max_current_dpd,
        CASE WHEN c.max_dpd_primary_open IS NULL THEN 'unknown' ELSE 'known' END AS max_current_dpd_coverage,
        c.past_due_cad AS overdue_cad,
        CASE WHEN c.past_due_cad IS NULL THEN 'unknown' ELSE 'known' END AS overdue_cad_coverage,
        c.past_due_usd AS overdue_usd,
        CASE WHEN c.past_due_usd IS NULL THEN 'unknown' ELSE 'known' END AS overdue_usd_coverage,
        c.attempts_7d AS outbound_attempts_7d,
        CASE WHEN c.attempts_7d IS NULL THEN 'unknown' ELSE 'known' END AS outbound_attempts_7d_coverage,
        c.attempts_30d AS outbound_attempts_30d,
        CASE WHEN c.attempts_30d IS NULL THEN 'unknown' ELSE 'known' END AS outbound_attempts_30d_coverage,
        c.rpc_30d AS rpc_30d,
        CASE WHEN c.rpc_30d IS NULL THEN 'unknown' ELSE 'known' END AS rpc_30d_coverage,
        CASE
          WHEN c.attempts_30d IS NULL OR c.rpc_30d IS NULL THEN NULL
          WHEN c.attempts_30d = 0 THEN NULL
          ELSE c.rpc_30d * 1.0 / c.attempts_30d
        END AS prior_rpc_rate_30d,
        CASE
          WHEN c.attempts_30d IS NULL OR c.rpc_30d IS NULL THEN 'unknown'
          WHEN c.attempts_30d = 0 THEN 'not_applicable'
          ELSE 'known'
        END AS prior_rpc_rate_30d_coverage,
        CASE WHEN c.attempts_30d IS NULL THEN NULL ELSE c.attempts_30d END AS prior_rpc_support_30d,
        CASE WHEN c.attempts_30d IS NULL THEN 'unknown' ELSE 'known' END AS prior_rpc_support_30d_coverage,
        coalesce(o.n_open_cases_from_registry, 0) AS n_open_cases,
        'known' AS n_open_cases_coverage,
        c.worst_open_case_id AS worst_open_case_id,
        CASE WHEN c.worst_open_case_id IS NULL THEN 'unknown' ELSE 'known' END AS worst_open_case_id_coverage,
        c.n_active_plans AS n_active_plans,
        'known' AS n_active_plans_coverage,
        coalesce(b.promise_break_count_prior, 0) AS promise_break_count_prior,
        'known' AS promise_break_count_prior_coverage,
        c.cease_contact AS cease_contact,
        CASE WHEN c.cease_contact IS NULL THEN 'unknown' ELSE 'known' END AS cease_contact_coverage,
        c.deceased AS deceased,
        CASE WHEN c.deceased IS NULL THEN 'unknown' ELSE 'known' END AS deceased_coverage,
        c.bankruptcy AS bankruptcy,
        CASE WHEN c.bankruptcy IS NULL THEN 'unknown' ELSE 'known' END AS bankruptcy_coverage,
        c.consumer_proposal AS consumer_proposal,
        CASE WHEN c.consumer_proposal IS NULL THEN 'unknown' ELSE 'known' END AS consumer_proposal_coverage,
        c.national_dncl_telemarketing_only AS national_dncl_telemarketing_only,
        CASE WHEN c.national_dncl_telemarketing_only IS NULL THEN 'unknown' ELSE 'known' END AS national_dncl_telemarketing_only_coverage,
        c.internal_do_not_call AS internal_do_not_call,
        CASE WHEN c.internal_do_not_call IS NULL THEN 'unknown' ELSE 'known' END AS internal_do_not_call_coverage
      FROM gold.c360_customer c
      LEFT JOIN breaks b ON b.golden_id = c.golden_id
      LEFT JOIN opens o ON o.golden_id = c.golden_id
      {one_customer}
    )
    SELECT
      v.golden_id,
      {names},
      {coverage}
    FROM v
    """


def compute_features(
    golden_id: str,
    as_of: str,
    knowledge_cutoff: str,
    source_snapshot_id: str,
    definition_version: str,
    con=None,
    exclude_promise_id: str | None = None,
) -> dict:
    if definition_version != DEFINITION_VERSION:
        raise ValueError(f"definition_version {definition_version!r} is not {DEFINITION_VERSION}")
    owns = con is None
    if owns:
        from layer2.connect import connect

        con = connect()
    sql = feature_select(as_of, exclude_promise_id, only_golden_id=True) + " WHERE v.golden_id = ?"
    cursor = con.execute(sql, [golden_id, golden_id, golden_id, golden_id])
    row = cursor.fetchone()
    if row is None:
        if owns:
            con.close()
        raise KeyError(golden_id)
    columns = [item[0] for item in cursor.description]
    raw = dict(zip(columns, row))
    values = {name: _plain(raw[name]) for name in VALUE_COLUMNS}
    coverage = {name: raw[f"{name}_coverage"] for name in VALUE_COLUMNS}
    if owns:
        con.close()
    return {
        "golden_id": golden_id,
        "as_of": as_of,
        "knowledge_cutoff": knowledge_cutoff,
        "source_snapshot_id": source_snapshot_id,
        "definition_version": definition_version,
        "observation": "current_reconstruction",
        "values": values,
        "coverage": coverage,
    }


def _plain(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if type(value).__name__ == "Decimal":
        return str(value)
    return value
