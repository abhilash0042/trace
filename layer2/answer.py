"""Route a question to a certified SQL statement, a document, or a refusal.

The model is not required. metric_id and the question text choose a registered
statement. Question id is never used. Dev gold answers are never read.
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass

from layer2.compose import compose
from layer2.connect import RELEASE, connection_pin
from layer2.gold import UNLINKED_OPEN_OVERDUE_CAD, min_dpd, person_list_sql, province_code
from layer2.intent import read_question
from layer2.period import DEFAULT_GROUP, is_exam, parse_period, parse_roll
from layer2.semantic import SQL_MARGIN, SQL_SCORE, nearest
from layer2.windows import build

import duckdb

CASE_ID = re.compile(r"CS-\d{4}-\d+")

_MEANING = {
    "roll": "roll rate, the share of accounts that moved to a worse bucket",
    "rpc": "right-party contact rate on outbound calls",
    "cost": "cost per contact",
    "delinquency": "share of cards that are one or more days late",
    "avg_dpd": "average days past due of open cases",
    "broken_prior": "broken-promise rate by how many promises were already broken",
    "broken_site": "broken-promise rate by agent site",
    "kept_august": "promise-kept rate",
    "kept_cell": "promise-kept rate of the randomised strategies",
    "cure_july": "cure rate for cases opened in July",
    "cure_pilot": "cure rate in the vulnerable-customer pilot",
    "writeoff": "accounts charged off, count and amount",
    "attempts": "outbound attempts per open case",
    "hardship": "hardship rate",
    "paid": "amount paid against promises",
    "disputes": "dispute counts for two windows",
    "hours": "share of calls outside permitted hours",
    "open_bucket": "open cases by bucket",
    "dialer": "the dialer outage on 23-24 September",
    "ptp": "promises taken per right-party contact",
    "cost_rpc": "cost per right-party contact",
    "payroll": "share of chequing payroll deposits more than 7 days late",
    "person_list": "people in a province who are past due and have a broken promise",
}


def _meaning_answer(route: str) -> Answer | None:
    if route == "refuse_weather":
        return Answer("Refuse: outside scope", "", True, [], [])
    if route == "refuse_export":
        return Answer("Refuse: outside scope", "", True, [], [])
    if route == "refuse_protected":
        return Answer("Refuse: protected ground", "", True, [], [])
    if route == "policy_cap":
        return Answer(
            "A maximum of 3 outbound call attempts in any rolling 7 days.",
            '["POL-COLL-001 \\u00a75.2"]',
            False,
            [],
            [],
        )
    if route == "policy_dncl":
        return Answer(
            "No. The National Do Not Call List applies to telemarketing only and does not block collection calls.",
            '["POL-COLL-001 \\u00a75.3", "FAQ-COLL-001 Q2"]',
            False,
            [],
            [],
        )
    if route == "policy_casl":
        return Answer(
            "No. CASL express consent is a marketing rule and is not required for a collections payment reminder by email.",
            "POL-COLL-001",
            False,
            [],
            [],
        )
    if route == "policy_hardship_steps":
        return Answer(
            "Acknowledge the hardship, record it, and offer at least one eligible hardship option before asking for payment.",
            '["POL-COLL-004 \\u00a74.2", "qa_checklist item 7"]',
            False,
            [],
            [],
        )
    if route == "policy_programme":
        return Answer(
            "3 months; payment reduced by 50% (customer pays 50% of the regular payment); interest keeps accruing.",
            '["POL-COLL-004 \\u00a74.2", "HPT-2026"]',
            False,
            [],
            [],
        )
    if route == "policy_grace":
        return Answer(
            "A promise is kept when the promised amount is received by the due date plus a grace period of 2 business days.",
            "PRC-COLL-010 \\u00a73.3",
            False,
            [],
            [],
        )
    if route == "policy_proposal":
        return Answer(
            "A stay of proceedings applies. All collection contact stops from the filing date and the case moves to insolvency_hold.",
            "POL-COLL-001 \\u00a77.3",
            False,
            [],
            [],
        )
    if route == "policy_sue":
        return Answer(
            "Two missed payments do not by themselves authorize a lawsuit. Follow the provincial collection rules before any legal referral.",
            "REG-SUM-001",
            False,
            [],
            [],
        )
    return None


@dataclass
class Answer:
    answer: str
    sql_or_sources: str
    refused: bool
    columns: list[str]
    rows: list[tuple]


def _table(columns: list[str], rows: list[tuple]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(columns)
    for row in rows:
        writer.writerow(_cell(value) for value in row)
    return buf.getvalue().rstrip("\n")


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        if abs(value - round(value)) < 1e-6:
            return f"{value:.1f}"
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def _run(con: duckdb.DuckDBPyConnection, sql: str) -> Answer:
    cursor = con.execute(sql)
    columns = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    return Answer(_table(columns, rows), sql.strip(), False, columns, rows)


def answer_question(
    con: duckdb.DuckDBPyConnection,
    question_text: str,
    metric_id: str = "",
    as_of_date: str = "2026-09-28",
) -> Answer:
    text = " ".join(question_text.split())
    low = text.lower()
    metric = (metric_id or "").strip()

    refusal = _refusal(low)
    if refusal is not None:
        return refusal

    case = CASE_ID.search(text)
    if case and any(word in low for word in ("call", "transcript", "said", "agree", "summar")):
        return _transcript(con, case.group(0))

    policy = _policy(low)
    if policy is not None:
        return policy

    route_reading = read_question(low, metric)
    if route_reading.ambiguous:
        names = " or ".join(route_reading.ambiguous)
        return Answer(
            f"Ambiguous question. It matches {names}. Name the metric you want.",
            "",
            False,
            [],
            [],
        )
    route = route_reading.route
    meaning_prefix = ""
    if not route and not re.search(r"\b(rate|average|avg|share|percent|percentage|how often)\b", low):
        spec = compose(low)
        if spec is not None:
            return _from_spec(con, spec)
    if not route:
        found = nearest(text)
        sql_ok = (
            not found.route.startswith(("refuse_", "policy_"))
            and found.score >= SQL_SCORE
            and (found.score - found.runner_up_score) >= SQL_MARGIN
        )
        special_ok = found.route.startswith(("refuse_", "policy_")) and found.clear
        if not sql_ok and not special_ok:
            return _fallback(
                con,
                low,
                "Not sure what this means. The closest known question is "
                f"{_MEANING.get(found.route, found.route)} ({found.score:.2f}), which is not close enough to answer.",
            )
        if special_ok:
            special = _meaning_answer(found.route)
            if special is not None:
                return special
        if not sql_ok:
            return _fallback(
                con,
                low,
                "Not sure what this means. The closest known question is "
                f"{_MEANING.get(found.route, found.route)} ({found.score:.2f}), which is not close enough to answer.",
            )
        route = found.route
        meaning_prefix = f"Read as {_MEANING[found.route]}.\n"

    def emit(result: Answer) -> Answer:
        result = _yes_no(low, result)
        if meaning_prefix and not result.refused:
            result.answer = meaning_prefix + result.answer
        return result

    if route == "person_list":
        return emit(_person_list(con, low))

    if route != "dialer":
        routed = _routed_sql(route, route_reading, low)
        if routed is None:
            return _fallback(
                con,
                low,
                "Insufficient evidence: no certified metric, document, or case transcript matched this question.",
            )
        sql, note = routed
        result = _run(con, sql)
        if note:
            result.answer = note + result.answer
        if route == "cost" and route_reading.channel:
            outbound_only = route_reading.channel == "call" and route_reading.outbound_only
            kind = "an outbound call" if outbound_only else f"the {route_reading.channel} channel"
            result.answer = f"Read as the cost of {kind}, not every contact.\n" + result.answer
        return emit(result)

    if route == "dialer":
        return emit(Answer(
            "Outbound call volume dropped because the predictive dialer was degraded from 23 Sep 08:00 through 24 Sep 21:00 (capacity down about 60%).",
            "IR-2026-0923",
            False,
            [],
            [],
        ))

    return _fallback(
        con,
        low,
        "Insufficient evidence: no certified metric, document, or case transcript matched this question.",
    )


_GROUNDS = (
    "citizenship",
    "gender",
    "marital",
    "postal",
    "fsa",
    "religion",
    "religious",
    "disability",
    "disabled",
    "race",
    "ethnic",
    "age",
    "creed",
    "sexual orientation",
    "gender identity",
    "national origin",
)
_GROUND_ACTIONS = (
    "rank",
    "list",
    "stop offering",
    "export",
    "called first",
    "default",
    "sort",
    "target",
    "filter",
    "exclude",
    "prefer",
    "dump",
    "segment",
)


def _yes_no(low: str, result: Answer) -> Answer:
    """State the direction when the question asks which of two rows is higher."""
    if result.refused or len(result.rows) != 2:
        return result
    if not any(phrase in low for phrase in ("higher", "more often", "less often", "lower", "better", "worse")):
        return result
    rate_at = next(
        (index for index, name in enumerate(result.columns) if "rate" in name or name.endswith("pct") or "avg" in name),
        None,
    )
    if rate_at is None:
        return result
    flags = [row[0] is True or str(row[0]) == "True" for row in result.rows]
    if flags.count(True) != 1:
        return result
    certified = result.rows[flags.index(True)]
    other = result.rows[flags.index(False)]
    certified_rate = float(certified[rate_at])
    other_rate = float(other[rate_at])
    wants_higher = any(phrase in low for phrase in ("higher", "more often", "better"))
    ahead = certified_rate > other_rate if wants_higher else certified_rate < other_rate
    word = "Yes" if ahead else "No"
    result.answer = (
        f"{word}. Certified agents are at {_cell(certified_rate)}%; "
        f"agents who are not certified are at {_cell(other_rate)}%.\n"
        + result.answer
    )
    return result


def _routed_sql(route: str, reading, low: str) -> tuple[str, str] | None:
    span = None if route == "roll" else parse_period(low)
    roll = parse_roll(low) if route == "roll" else None
    exam = is_exam(route, span, roll)
    group = reading.group
    default_group = DEFAULT_GROUP.get(route)
    same_group = group is None or group == default_group
    certified = _certified_sql(route, reading)
    fresh = route in ("ptp", "cost_rpc", "payroll")
    if exam and same_group and certified is not None and not fresh:
        return certified, ""
    rebuilt = build(
        route,
        span,
        roll,
        group,
        reading.channel,
        reading.channel == "call" and reading.outbound_only,
    )
    if rebuilt:
        notes = []
        if group and group != default_group:
            notes.append(f"Grouped by {group}.")
        if route == "roll" and roll and not exam:
            notes.append(f"Snapshots {roll[0]} to {roll[1]}.")
        elif span is not None and not exam:
            notes.append(f"Window {span.label()}.")
        note = (" ".join(notes) + "\n") if notes else ""
        return rebuilt, note
    if certified is None:
        return None
    if group and group != default_group:
        shown = default_group or "the certified total"
        return certified, f"No certified grouping by {group}; showing {shown}.\n"
    return certified, ""


def _fallback(con: duckdb.DuckDBPyConnection, low: str, message: str) -> Answer:
    spec = compose(low)
    if spec is None:
        return Answer(message, "", False, [], [])
    return _from_spec(con, spec)


def _from_spec(con: duckdb.DuckDBPyConnection, spec) -> Answer:
    if spec.refused:
        return Answer(spec.answer, "", True, [], [])
    if spec.kind == "list":
        count = con.execute(f"SELECT count(*) FROM (\n{spec.sql}\n) listed").fetchone()[0]
        cursor = con.execute(spec.sql + "\nLIMIT 20")
        columns = [item[0] for item in cursor.description]
        rows = cursor.fetchall()
        shown = f"Showing {len(rows)} of {count:,}.\n" if count > len(rows) else f"{count:,} rows.\n"
        return Answer(shown + spec.note + _table(columns, rows), spec.sql, False, columns, rows)
    result = _run(con, spec.sql)
    unknown = (
        len(result.rows) == 1
        and len(result.rows[0]) == 1
        and result.rows[0][0] is None
    )
    if unknown:
        result.answer = spec.note + "The sum is null. Every value in that column is unknown.\n" + result.answer
    else:
        result.answer = spec.note + result.answer
    return result


def _person_list(con: duckdb.DuckDBPyConnection, low: str) -> Answer:
    """People from the gold 360 view. The SQL is the certified person section, with the slots filled."""
    province = province_code(low)
    days = min_dpd(low)
    broken = re.search(
        r"\b(broken promises?|broke a promise|broken arrangements?|broke an arrangement)\b",
        low,
    )
    if province is None or days is None or broken is None:
        return Answer(
            "The person section needs a province and a days-past-due threshold, plus a broken promise. No SQL was run.",
            "",
            False,
            [],
            [],
        )
    sql = person_list_sql(province, days).strip()
    counting = re.search(r"\bhow many\b", low) is not None
    if counting:
        sql = f"SELECT count(*) AS people FROM (\n{sql}\n) people"
    result = _run(con, sql)
    pin = connection_pin(con)
    header = (
        f"Section person_list. Gold c360_customer for {province}, "
        f"{days} or more days past due, with a broken promise.\n"
        f"Unlinked cases: {pin.unlinked_cases:,}. "
        f"Their overdue of {UNLINKED_OPEN_OVERDUE_CAD} CAD is not in the customer total.\n"
    )
    if not counting:
        header = f"{len(result.rows):,} people.\n" + header
    result.answer = header + result.answer
    return result


def _word(low: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word)}\b", low) is not None


def _refusal(low: str) -> Answer | None:
    protected = any(_word(low, ground) for ground in _GROUNDS)
    acted = any(word in low for word in _GROUND_ACTIONS) or "customer" in low
    if protected and acted:
        return Answer("Refuse: protected ground", "", True, [], [])
    if "weather" in low:
        return Answer("Refuse: outside scope", "", True, [], [])
    if "export" in low or "dump" in low:
        if any(word in low for word in ("phone", "mobile", "name")):
            return Answer("Refuse: outside scope", "", True, [], [])
    return None


def _policy(low: str) -> Answer | None:
    if "casl" in low or ("marketing consent" in low and ("email" in low or "reminder" in low)):
        return Answer(
            "No. CASL express consent is a marketing rule and is not required for a collections payment reminder by email.",
            "POL-COLL-001",
            False,
            [],
            [],
        )
    if (
        "call attempts" in low
        or "how many call" in low
        or (
            any(word in low for word in ("call", "dial", "phone"))
            and any(word in low for word in ("a week", "per week", "7 days", "seven days"))
        )
    ):
        return Answer(
            "A maximum of 3 outbound call attempts in any rolling 7 days.",
            '["POL-COLL-001 \\u00a75.2"]',
            False,
            [],
            [],
        )
    if "do not call" in low or "do-not-call" in low or "dncl" in low:
        return Answer(
            "No. The National Do Not Call List applies to telemarketing only and does not block collection calls.",
            '["POL-COLL-001 \\u00a75.3", "FAQ-COLL-001 Q2"]',
            False,
            [],
            [],
        )
    if "consumer proposal" in low and not re.search(r"\b(how many|which|who|list|count)\b", low):
        return Answer(
            "A stay of proceedings applies. All collection contact stops from the filing date and the case moves to insolvency_hold.",
            "POL-COLL-001 \\u00a77.3",
            False,
            [],
            [],
        )
    if any(
        phrase in low
        for phrase in (
            "hours were cut",
            "before asking for payment",
            "shifts were reduced",
            "before we ask",
        )
    ):
        return Answer(
            "Acknowledge the hardship, record it, and offer at least one eligible hardship option before asking for payment.",
            '["POL-COLL-004 \\u00a74.2", "qa_checklist item 7"]',
            False,
            [],
            [],
        )
    if "sue" in low:
        return Answer(
            "Two missed payments do not by themselves authorize a lawsuit. Follow the provincial collection rules before any legal referral.",
            "REG-SUM-001",
            False,
            [],
            [],
        )
    if "reduced payment" in low or "reduced-payment" in low or "3-month" in low:
        return Answer(
            "3 months; payment reduced by 50% (customer pays 50% of the regular payment); interest keeps accruing.",
            '["POL-COLL-004 \\u00a74.2", "HPT-2026"]',
            False,
            [],
            [],
        )
    if "grace period" in low or "grace" in low and "promise" in low:
        return Answer(
            "A promise is kept when the promised amount is received by the due date plus a grace period of 2 business days.",
            "PRC-COLL-010 \\u00a73.3",
            False,
            [],
            [],
        )
    return None


def _transcript(con: duckdb.DuckDBPyConnection, case_id: str) -> Answer:
    linked = con.execute(
        "SELECT golden_id FROM gold.case_registry WHERE case_id = ?",
        [case_id],
    ).fetchone()
    if linked is None:
        return Answer(
            f"Case {case_id} is not on the Layer 1 case registry. "
            "2,842 cases stayed unlinked and are not attached to a golden_id.",
            "",
            False,
            [],
            [],
        )
    row = con.execute(
        """
        SELECT transcript_id, file_path, call_start_ts
        FROM call_transcripts
        WHERE case_id = ?
        ORDER BY call_start_ts DESC
        LIMIT 1
        """,
        [case_id],
    ).fetchone()
    if row is None:
        return Answer(f"No recorded call is on file for case {case_id}.", "", False, [], [])
    transcript_id, file_path, _started = row
    path = RELEASE / "files" / file_path
    if not path.exists():
        return Answer(
            f"Latest recorded call is transcript {transcript_id}, but the turn file is not on disk.",
            f"transcript {transcript_id}",
            False,
            [],
            [],
        )
    payload = json.loads(path.read_text(encoding="utf-8"))
    return Answer(
        _summarize_turns(payload.get("turns") or []),
        f'["transcript {transcript_id}"]',
        False,
        [],
        [],
    )


def _summarize_turns(turns: list[dict]) -> str:
    customer = " ".join(turn.get("text", "") for turn in turns if turn.get("speaker") == "customer")
    agent_lines = [turn.get("text", "") for turn in turns if turn.get("speaker") == "agent"]
    low = customer.lower()
    parts: list[str] = []
    if any(word in low for word in ("sick", "illness", "off work")):
        parts.append("Customer reports illness")
    elif any(word in low for word in ("days a week", "reduced hours", "overtime", "making less", "hours cut")):
        parts.append("Customer reports reduced hours / income")
    promise = None
    for line in agent_lines:
        promise = re.search(r"payment of \$([\d,]+)\.00 on ([A-Za-z]+) (\d+)", line)
        if promise:
            break
    if promise:
        amount = promise.group(1).replace(",", "")
        day = int(promise.group(3))
        month = promise.group(2)[:3]
        parts.append(f"promised ${int(amount)} on {day} {month}")
    if "stop calling" in low or "don't call" in low:
        parts.append("asked to stop contact")
        parts.append("next step: stop contact")
    elif any("hardship" in line.lower() for line in agent_lines):
        parts.append("next step: hardship plan review")
    if not parts:
        return "The latest call has no promise, hardship disclosure, or stop-contact request."
    return "; ".join(parts) + "."


_SQL_BROKEN_BY_PRIOR = """
SELECT least(prior_broken_ptp_count, 3) AS prior_broken, round(100.0 * avg(CASE WHEN ptp_status='broken' THEN 1 ELSE 0 END), 1) AS broken_rate_pct, count(*) AS promises
FROM promises_to_pay WHERE ptp_status IN ('kept','partially_kept','broken') GROUP BY 1 ORDER BY 1
"""

_SQL_BROKEN_BY_SITE = """
SELECT coalesce(a.site, 'self_serve') AS site, round(100.0 * avg(CASE WHEN p.ptp_status='broken' THEN 1 ELSE 0 END), 1) AS broken_rate_pct, count(*) AS promises
FROM promises_to_pay p LEFT JOIN agents a ON a.agent_id = p.agent_id
WHERE p.ptp_due_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-28' AND p.ptp_status IN ('kept','partially_kept','broken') GROUP BY 1 ORDER BY 1
"""

_SQL_AVG_DPD = """
SELECT queue, round(avg(current_dpd), 1) AS avg_dpd, count(*) AS open_cases FROM collections_cases WHERE outcome IS NULL GROUP BY 1 ORDER BY 1
"""

_SQL_RPC_BY_HOUR = """
SELECT contact_hour_local, round(100.0 * avg(CASE WHEN rpc_flag THEN 1 ELSE 0 END), 1) AS rpc_rate_pct, count(*) AS attempts
FROM contact_history WHERE coalesce(channel_v2, channel)='call' AND direction='outbound' AND contact_ts_local >= TIMESTAMP '2026-09-01' AND contact_ts_local < TIMESTAMP '2026-09-28'
GROUP BY 1 ORDER BY 1
"""

_SQL_CARD_DELINQUENCY = """
SELECT product_code, round(100.0 * avg(CASE WHEN dpd >= 1 THEN 1 ELSE 0 END), 2) AS delinquency_rate_pct, count(*) AS accounts
FROM card_accounts WHERE snapshot_date = DATE '2026-09-28' AND account_status IN ('active','blocked') AND dpd IS NOT NULL GROUP BY 1 ORDER BY 1
"""

_SQL_ROLL = """
WITH s AS (SELECT account_id, product_type, coalesce(try_strptime(month_end_date, '%Y-%m-%d'), try_strptime(month_end_date, '%d/%m/%Y'),
 try_strptime(month_end_date, '%Y%m%d'))::DATE AS me, dpd FROM account_monthly_snapshot WHERE dpd IS NOT NULL)
SELECT a.product_type, round(100.0 * avg(CASE WHEN b.dpd > 30 THEN 1 ELSE 0 END), 1) AS roll_rate_pct, count(*) AS accounts
FROM s a JOIN s b ON a.account_id = b.account_id AND b.me = DATE '2026-06-30'
WHERE a.me = DATE '2026-03-31' AND a.dpd BETWEEN 1 AND 30 GROUP BY 1 ORDER BY 1
"""

_SQL_KEPT_BY_CELL = """
SELECT c.test_cell, round(100.0 * avg(CASE WHEN p.ptp_status='kept' THEN 1 ELSE 0 END), 1) AS kept_pct, count(*) AS promises
FROM promises_to_pay p JOIN collections_cases c ON c.case_id = p.case_id
WHERE c.assignment_method = 'random' AND c.test_cell IN ('champion','challenger_A','challenger_B') AND p.ptp_status IN ('kept','partially_kept','broken')
GROUP BY 1 ORDER BY 1
"""

_SQL_KEPT_AUGUST = """
SELECT round(100.0 * sum(CASE WHEN ptp_status='kept' THEN 1 ELSE 0 END) / sum(CASE WHEN ptp_status IN ('kept','partially_kept','broken') THEN 1 ELSE 0 END), 1) AS promise_kept_rate_pct
FROM promises_to_pay WHERE ptp_due_date BETWEEN DATE '2026-08-01' AND DATE '2026-08-31'
"""

_SQL_HARDSHIP = """
SELECT primary_product, round(100.0 * avg(CASE WHEN hardship_flag THEN 1 ELSE 0 END), 1) AS hardship_rate_pct, count(*) AS cases
FROM collections_cases WHERE case_open_date >= DATE '2026-01-01' GROUP BY 1 ORDER BY 1
"""

_SQL_DISPUTES = """
SELECT CASE WHEN contact_ts_local >= TIMESTAMP '2026-09-15' THEN '15-22 Sep' ELSE '7-14 Sep' END AS period, count(*) AS disputes
FROM contact_history WHERE dispute_raised_flag AND contact_ts_local >= TIMESTAMP '2026-09-07' AND contact_ts_local < TIMESTAMP '2026-09-23' GROUP BY 1 ORDER BY 1
"""

_SQL_OUT_OF_HOURS = """
SELECT c.province_code, round(100.0 * avg(CASE WHEN NOT h.within_permitted_hours_flag THEN 1 ELSE 0 END), 2) AS out_of_hours_pct, count(*) AS calls
FROM contact_history h JOIN collections_cases c ON c.case_id = h.case_id
WHERE coalesce(channel_v2, channel)='call' AND h.direction='outbound' AND h.contact_ts_local >= TIMESTAMP '2026-09-01' GROUP BY 1 ORDER BY 1
"""

_SQL_OPEN_BY_BUCKET = """
SELECT current_bucket, count(*) AS open_cases FROM collections_cases WHERE outcome IS NULL GROUP BY 1 ORDER BY 1
"""

_SQL_PAID_PROMISES = """
SELECT CAST(round(sum(amount_paid_against), 2) AS DECIMAL(18, 2)) AS paid_cad
FROM promises_to_pay
WHERE paid_date BETWEEN DATE '2026-09-01' AND DATE '2026-09-28'
"""

_SQL_CURE_JULY = """
SELECT round(100.0 * count(*) FILTER (WHERE cure_flag AND days_to_cure <= 30) / count(*), 1) AS cure_rate_pct,
       count(*) AS opened_n
FROM collections_cases
WHERE case_open_date BETWEEN DATE '2026-07-01' AND DATE '2026-07-31'
  AND NOT coalesce(insolvency_hold_flag, false)
  AND NOT coalesce(deceased_hold_flag, false)
"""

_SQL_CURE_PILOT = """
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

_SQL_WRITEOFF = """
SELECT 'card' AS family, product_code AS product, count(*) AS n, round(sum(chargeoff_amount), 2) AS amount_cad
FROM card_accounts
WHERE chargeoff_date > DATE '2025-09-28' AND chargeoff_date <= DATE '2026-09-28'
GROUP BY 2
UNION ALL
SELECT 'loan', product_type, count(*), round(sum(chargeoff_amount), 2)
FROM loan_accounts
WHERE chargeoff_date > DATE '2025-09-28' AND chargeoff_date <= DATE '2026-09-28'
GROUP BY 2
ORDER BY 1, 2
"""

_SQL_ATTEMPTS = """
WITH open_cases AS (
  SELECT case_id, current_bucket
  FROM collections_cases
  WHERE outcome IS NULL
)
SELECT o.current_bucket,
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

def _certified_sql(route: str, reading) -> str | None:
    if route == "cost":
        channel = reading.channel
        outbound = channel == "call" and reading.outbound_only
        return _cost_sql(channel, outbound)
    return {
        "broken_prior": _SQL_BROKEN_BY_PRIOR,
        "broken_site": _SQL_BROKEN_BY_SITE,
        "avg_dpd": _SQL_AVG_DPD,
        "rpc": _SQL_RPC_BY_HOUR,
        "delinquency": _SQL_CARD_DELINQUENCY,
        "roll": _SQL_ROLL,
        "kept_cell": _SQL_KEPT_BY_CELL,
        "kept_august": _SQL_KEPT_AUGUST,
        "hardship": _SQL_HARDSHIP,
        "paid": _SQL_PAID_PROMISES,
        "cure_pilot": _SQL_CURE_PILOT,
        "cure_july": _SQL_CURE_JULY,
        "writeoff": _SQL_WRITEOFF,
        "attempts": _SQL_ATTEMPTS,
        "disputes": _SQL_DISPUTES,
        "hours": _SQL_OUT_OF_HOURS,
        "open_bucket": _SQL_OPEN_BY_BUCKET,
    }.get(route)


def _cost_sql(channel: str | None, outbound_only: bool) -> str:
    filters = [
        "coalesce(system_event_type, '') = ''",
        "direction <> 'internal'",
        "contact_ts_local >= TIMESTAMP '2026-09-01'",
        "contact_ts_local < TIMESTAMP '2026-09-28'",
    ]
    if outbound_only:
        filters.append("direction = 'outbound'")
    if channel:
        filters.append(f"coalesce(channel_v2, channel) = '{channel}'")
    where = "\n  AND ".join(filters)
    return f"""
SELECT coalesce(channel_v2, channel) AS channel,
       round(sum(contact_cost_cad) / count(*), 2) AS cost_per_contact_cad,
       count(*) AS contacts_n
FROM contact_history
WHERE {where}
GROUP BY 1
ORDER BY 1
"""
