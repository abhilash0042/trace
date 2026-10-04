"""Certified SQL with a different month or an allowlisted grouping.

The strings in answer.py stay the exam-window statements. This module is used
only when the question names another window or another grouping.
"""

from __future__ import annotations

from layer2.period import (
    AUG,
    JUL,
    Q3,
    ROLL,
    SEP,
    Span,
    TRAIL,
    YTD,
    contact_bounds,
    date_predicate,
    exam_span,
)

_STATUS = "ptp_status IN ('kept','partially_kept','broken')"


def build(
    route: str,
    span: Span | None,
    roll: tuple[str, str] | None,
    group: str | None,
    channel: str | None = None,
    outbound_only: bool = False,
) -> str | None:
    span = span or exam_span(route)
    if route in ("broken_prior", "broken_site"):
        return _broken(group or ("prior" if route == "broken_prior" else "site"), span or Q3)
    if route in ("kept_august", "kept_cell"):
        return _kept(group, span or AUG, route == "kept_cell")
    if route == "cure_july":
        return _cure(group, span or JUL, pilot=False)
    if route == "cure_pilot":
        return _cure(group, span or JUL, pilot=True)
    if route == "rpc":
        return _rpc(group or "hour", span or SEP)
    if route == "cost":
        return _cost(group or "channel", span or SEP, channel, outbound_only)
    if route == "paid":
        return _paid(span or SEP)
    if route == "hardship":
        return _hardship(group or "product", span or YTD)
    if route == "writeoff":
        return _writeoff(span or TRAIL)
    if route == "roll":
        return _roll(group or "product", roll or ROLL)
    if route == "delinquency":
        return _delinquency(group or "product", span)
    if route == "avg_dpd":
        return _avg_dpd(group or "queue")
    if route == "attempts":
        return _attempts(group or "bucket")
    if route == "open_bucket":
        return _open(group or "bucket")
    if route == "hours":
        return _hours(span or SEP)
    if route == "ptp":
        return _ptp(group, span or SEP)
    if route == "cost_rpc":
        return _cost_rpc(group or "channel", span or SEP)
    if route == "payroll":
        return _payroll(group, span)
    return None


def _broken(group: str, span: Span) -> str | None:
    where = f"{date_predicate('p.ptp_due_date', span)} AND p.{_STATUS}" if group != "prior" else _STATUS
    if group == "prior" and span is not None:
        where = f"{date_predicate('ptp_due_date', span)} AND {_STATUS}"
    if group == "prior":
        return f"""
SELECT least(prior_broken_ptp_count, 3) AS prior_broken,
       round(100.0 * avg(CASE WHEN ptp_status='broken' THEN 1 ELSE 0 END), 1) AS broken_rate_pct,
       count(*) AS promises
FROM promises_to_pay
WHERE {where}
GROUP BY 1 ORDER BY 1
"""
    if group == "site":
        return f"""
SELECT coalesce(a.site, 'self_serve') AS site,
       round(100.0 * avg(CASE WHEN p.ptp_status='broken' THEN 1 ELSE 0 END), 1) AS broken_rate_pct,
       count(*) AS promises
FROM promises_to_pay p
LEFT JOIN agents a ON a.agent_id = p.agent_id
WHERE {where}
GROUP BY 1 ORDER BY 1
"""
    if group == "province":
        return f"""
SELECT c.province_code AS province,
       round(100.0 * avg(CASE WHEN p.ptp_status='broken' THEN 1 ELSE 0 END), 1) AS broken_rate_pct,
       count(*) AS promises
FROM promises_to_pay p
JOIN collections_cases c ON c.case_id = p.case_id
WHERE {where}
GROUP BY 1 ORDER BY 1
"""
    if group == "product":
        return f"""
SELECT p.product,
       round(100.0 * avg(CASE WHEN p.ptp_status='broken' THEN 1 ELSE 0 END), 1) AS broken_rate_pct,
       count(*) AS promises
FROM promises_to_pay p
WHERE {date_predicate('p.ptp_due_date', span)} AND p.{_STATUS}
GROUP BY 1 ORDER BY 1
"""
    return None


def _kept(group: str | None, span: Span, cell: bool) -> str | None:
    if group == "cell" or (cell and group in (None, "cell")):
        return """
SELECT c.test_cell, round(100.0 * avg(CASE WHEN p.ptp_status='kept' THEN 1 ELSE 0 END), 1) AS kept_pct, count(*) AS promises
FROM promises_to_pay p JOIN collections_cases c ON c.case_id = p.case_id
WHERE c.assignment_method = 'random' AND c.test_cell IN ('champion','challenger_A','challenger_B') AND p.ptp_status IN ('kept','partially_kept','broken')
GROUP BY 1 ORDER BY 1
"""
    if group == "site":
        return f"""
SELECT coalesce(a.site, 'self_serve') AS site,
       round(100.0 * avg(CASE WHEN p.ptp_status='kept' THEN 1 ELSE 0 END), 1) AS kept_pct,
       count(*) AS promises
FROM promises_to_pay p
LEFT JOIN agents a ON a.agent_id = p.agent_id
WHERE {date_predicate('p.ptp_due_date', span)} AND p.{_STATUS}
GROUP BY 1 ORDER BY 1
"""
    if group in (None, "product") and group != "product":
        return f"""
SELECT round(100.0 * sum(CASE WHEN ptp_status='kept' THEN 1 ELSE 0 END) / sum(CASE WHEN {_STATUS} THEN 1 ELSE 0 END), 1) AS promise_kept_rate_pct
FROM promises_to_pay WHERE {date_predicate('ptp_due_date', span)}
"""
    if group == "product":
        return f"""
SELECT p.product,
       round(100.0 * avg(CASE WHEN p.ptp_status='kept' THEN 1 ELSE 0 END), 1) AS kept_pct,
       count(*) AS promises
FROM promises_to_pay p
WHERE {date_predicate('p.ptp_due_date', span)} AND p.{_STATUS}
GROUP BY 1 ORDER BY 1
"""
    return None


def _cure(group: str | None, span: Span, pilot: bool) -> str | None:
    if pilot and group in (None, "certified"):
        return """
SELECT a.vulnerable_customer_certified,
       round(100.0 * avg(CASE WHEN c.cure_flag AND c.days_to_cure <= 30 THEN 1 ELSE 0 END), 1) AS cure_rate_pct,
       count(*) AS cases
FROM collections_cases c
JOIN agents a ON a.agent_id = c.assigned_agent_id
WHERE c.assignment_method = 'random'
  AND c.hardship_flag
GROUP BY 1
ORDER BY 1
"""
    holds = """
  AND NOT coalesce(insolvency_hold_flag, false)
  AND NOT coalesce(deceased_hold_flag, false)
"""
    where = date_predicate("case_open_date", span)
    if pilot:
        where += " AND assignment_method = 'random' AND hardship_flag"
    if group == "product":
        return f"""
SELECT primary_product,
       round(100.0 * count(*) FILTER (WHERE cure_flag AND days_to_cure <= 30) / count(*), 1) AS cure_rate_pct,
       count(*) AS opened_n
FROM collections_cases
WHERE {where}
{holds}
GROUP BY 1 ORDER BY 1
"""
    if group == "province":
        return f"""
SELECT province_code,
       round(100.0 * count(*) FILTER (WHERE cure_flag AND days_to_cure <= 30) / count(*), 1) AS cure_rate_pct,
       count(*) AS opened_n
FROM collections_cases
WHERE {where}
{holds}
GROUP BY 1 ORDER BY 1
"""
    if group in (None,) and not pilot:
        return f"""
SELECT round(100.0 * count(*) FILTER (WHERE cure_flag AND days_to_cure <= 30) / count(*), 1) AS cure_rate_pct,
       count(*) AS opened_n
FROM collections_cases
WHERE {where}
{holds}
"""
    return None


def _rpc(group: str, span: Span) -> str | None:
    start, end = contact_bounds(span)
    where = (
        "coalesce(channel_v2, channel)='call' AND direction='outbound' "
        f"AND contact_ts_local >= TIMESTAMP '{start}' AND contact_ts_local < TIMESTAMP '{end}'"
    )
    if group == "hour":
        select = "contact_hour_local"
    elif group == "site":
        select = "coalesce(agent_site, 'unknown') AS site"
    elif group == "channel":
        select = "coalesce(channel_v2, channel) AS channel"
        where = (
            "direction='outbound' "
            f"AND contact_ts_local >= TIMESTAMP '{start}' AND contact_ts_local < TIMESTAMP '{end}'"
        )
    else:
        return None
    return f"""
SELECT {select}, round(100.0 * avg(CASE WHEN rpc_flag THEN 1 ELSE 0 END), 1) AS rpc_rate_pct, count(*) AS attempts
FROM contact_history WHERE {where}
GROUP BY 1 ORDER BY 1
"""


def _cost(group: str, span: Span, channel: str | None, outbound_only: bool) -> str | None:
    start, end = contact_bounds(span)
    filters = [
        "coalesce(system_event_type, '') = ''",
        "direction <> 'internal'",
        f"contact_ts_local >= TIMESTAMP '{start}'",
        f"contact_ts_local < TIMESTAMP '{end}'",
    ]
    if outbound_only:
        filters.append("direction = 'outbound'")
    if channel and group == "channel":
        filters.append(f"coalesce(channel_v2, channel) = '{channel}'")
    where = " AND ".join(filters)
    if group == "site":
        select = "coalesce(agent_site, 'unknown') AS site"
    elif group == "channel":
        select = "coalesce(channel_v2, channel) AS channel"
    else:
        return None
    return f"""
SELECT {select},
       round(sum(contact_cost_cad) / count(*), 2) AS cost_per_contact_cad,
       count(*) AS contacts_n
FROM contact_history
WHERE {where}
GROUP BY 1
ORDER BY 1
"""


def _paid(span: Span) -> str:
    return f"""
SELECT CAST(round(sum(amount_paid_against), 2) AS DECIMAL(18, 2)) AS paid_cad
FROM promises_to_pay
WHERE {date_predicate('paid_date', span)}
"""


def _hardship(group: str, span: Span) -> str | None:
    column = {"product": "primary_product", "province": "province_code", "queue": "queue"}.get(group)
    if column is None:
        return None
    return f"""
SELECT {column}, round(100.0 * avg(CASE WHEN hardship_flag THEN 1 ELSE 0 END), 1) AS hardship_rate_pct, count(*) AS cases
FROM collections_cases WHERE {date_predicate('case_open_date', span)} GROUP BY 1 ORDER BY 1
"""


def _writeoff(span: Span) -> str:
    card_where = date_predicate("chargeoff_date", span)
    loan_where = date_predicate("chargeoff_date", span)
    return f"""
SELECT 'card' AS family, product_code AS product, count(*) AS n, round(sum(chargeoff_amount), 2) AS amount_cad
FROM card_accounts
WHERE {card_where}
GROUP BY 2
UNION ALL
SELECT 'loan', product_type, count(*), round(sum(chargeoff_amount), 2)
FROM loan_accounts
WHERE {loan_where}
GROUP BY 2
ORDER BY 1, 2
"""


def _roll(group: str, roll: tuple[str, str]) -> str | None:
    if group != "product":
        return None
    start, end = roll
    return f"""
WITH s AS (SELECT account_id, product_type, coalesce(try_strptime(month_end_date, '%Y-%m-%d'), try_strptime(month_end_date, '%d/%m/%Y'),
 try_strptime(month_end_date, '%Y%m%d'))::DATE AS me, dpd FROM account_monthly_snapshot WHERE dpd IS NOT NULL)
SELECT a.product_type, round(100.0 * avg(CASE WHEN b.dpd > 30 THEN 1 ELSE 0 END), 1) AS roll_rate_pct, count(*) AS accounts
FROM s a JOIN s b ON a.account_id = b.account_id AND b.me = DATE '{end}'
WHERE a.me = DATE '{start}' AND a.dpd BETWEEN 1 AND 30 GROUP BY 1 ORDER BY 1
"""


def _delinquency(group: str, span: Span | None) -> str | None:
    if group != "product":
        return None
    day = "2026-09-28" if span is None or span == SEP else span.end
    return f"""
SELECT product_code, round(100.0 * avg(CASE WHEN dpd >= 1 THEN 1 ELSE 0 END), 2) AS delinquency_rate_pct, count(*) AS accounts
FROM card_accounts WHERE snapshot_date = DATE '{day}' AND account_status IN ('active','blocked') AND dpd IS NOT NULL GROUP BY 1 ORDER BY 1
"""


def _avg_dpd(group: str) -> str | None:
    column = {"queue": "queue", "bucket": "current_bucket", "province": "province_code"}.get(group)
    if column is None:
        return None
    return f"""
SELECT {column}, round(avg(current_dpd), 1) AS avg_dpd, count(*) AS open_cases
FROM collections_cases WHERE outcome IS NULL GROUP BY 1 ORDER BY 1
"""


def _attempts(group: str) -> str | None:
    column = {"bucket": "current_bucket", "queue": "queue"}.get(group)
    if column is None:
        return None
    return f"""
WITH open_cases AS (
  SELECT case_id, {column} AS grp
  FROM collections_cases
  WHERE outcome IS NULL
)
SELECT o.grp,
       round(count(h.contact_id)::DOUBLE / count(DISTINCT o.case_id), 2) AS attempts_per_case,
       count(DISTINCT o.case_id) AS cases_n
FROM open_cases o
LEFT JOIN contact_history h
  ON h.case_id = o.case_id
 AND h.direction = 'outbound'
 AND coalesce(h.system_event_type, '') = ''
GROUP BY 1
ORDER BY 1
"""


def _open(group: str) -> str | None:
    column = {"bucket": "current_bucket", "queue": "queue", "province": "province_code"}.get(group)
    if column is None:
        return None
    return f"""
SELECT {column}, count(*) AS open_cases FROM collections_cases WHERE outcome IS NULL GROUP BY 1 ORDER BY 1
"""


def _hours(span: Span) -> str:
    start, end = contact_bounds(span)
    return f"""
SELECT c.province_code, round(100.0 * avg(CASE WHEN NOT h.within_permitted_hours_flag THEN 1 ELSE 0 END), 2) AS out_of_hours_pct, count(*) AS calls
FROM contact_history h JOIN collections_cases c ON c.case_id = h.case_id
WHERE coalesce(channel_v2, channel)='call' AND h.direction='outbound'
  AND h.contact_ts_local >= TIMESTAMP '{start}' AND h.contact_ts_local < TIMESTAMP '{end}'
GROUP BY 1 ORDER BY 1
"""


def _ptp(group: str | None, span: Span) -> str:
    start, end = contact_bounds(span)
    where = (
        "coalesce(channel_v2, channel) = 'call' AND direction = 'outbound' AND rpc_flag "
        "AND coalesce(system_event_type, '') = '' "
        f"AND contact_ts_local >= TIMESTAMP '{start}' AND contact_ts_local < TIMESTAMP '{end}'"
    )
    metric = "round(100.0 * avg(CASE WHEN ptp_made_flag THEN 1 ELSE 0 END), 1) AS ptp_rate_pct, count(*) AS rpc_contacts"
    if group == "site":
        return f"""
SELECT coalesce(agent_site, 'unknown') AS site, {metric}
FROM contact_history WHERE {where}
GROUP BY 1 ORDER BY 1
"""
    if group == "hour":
        return f"""
SELECT contact_hour_local, {metric}
FROM contact_history WHERE {where}
GROUP BY 1 ORDER BY 1
"""
    return f"""
SELECT {metric}
FROM contact_history WHERE {where}
"""


def _cost_rpc(group: str, span: Span) -> str | None:
    start, end = contact_bounds(span)
    where = (
        "coalesce(system_event_type, '') = '' AND direction <> 'internal' "
        f"AND contact_ts_local >= TIMESTAMP '{start}' AND contact_ts_local < TIMESTAMP '{end}'"
    )
    metric = (
        "round(sum(contact_cost_cad) / nullif(count(*) FILTER (WHERE rpc_flag), 0), 2) AS cost_per_rpc_cad, "
        "count(*) FILTER (WHERE rpc_flag) AS rpc_n"
    )
    if group == "site":
        select = "coalesce(agent_site, 'unknown') AS site"
    elif group == "channel":
        select = "coalesce(channel_v2, channel) AS channel"
    elif group is None:
        return f"""
SELECT {metric}
FROM contact_history WHERE {where}
"""
    else:
        return None
    return f"""
SELECT {select}, {metric}
FROM contact_history WHERE {where}
GROUP BY 1 ORDER BY 1
"""


def _payroll(group: str | None, span: Span | None) -> str | None:
    day = "2026-09-28" if span is None or span == SEP else span.end
    where = (
        f"snapshot_date = DATE '{day}' AND lower(product_type) = 'chequing' AND payroll_deposit_flag"
    )
    metric = (
        "round(100.0 * avg(CASE WHEN payroll_delay_days > 7 THEN 1 ELSE 0 END), 1) AS payroll_delay_share_pct, "
        "count(*) AS payroll_accounts"
    )
    if group == "product":
        return f"""
SELECT product_code, {metric}
FROM deposit_accounts WHERE {where}
GROUP BY 1 ORDER BY 1
"""
    return f"""
SELECT {metric}
FROM deposit_accounts WHERE {where}
"""
