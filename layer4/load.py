"""Load one customer's decision context from the published release."""

from __future__ import annotations

import json
from pathlib import Path

from layer2.connect import AS_OF, DATA, connect
from layer3.definitions import DEFINITION_VERSION, RELEASE_ID, compute_features
from layer4.policy import attempt_cap

ROOT = Path(__file__).resolve().parents[1]


def load_context(con, golden_id: str, *, exclude_promise_id: str | None = None) -> dict:
    features = compute_features(
        golden_id,
        AS_OF,
        AS_OF,
        RELEASE_ID,
        DEFINITION_VERSION,
        con=con,
        exclude_promise_id=exclude_promise_id,
    )
    person = con.execute(
        """
        SELECT preferred_language, time_zone_status, identity_status, province_code
        FROM gold.c360_customer WHERE golden_id = ?
        """,
        [golden_id],
    ).fetchone()
    identity_rule = con.execute(
        "SELECT identity_rule_version FROM gold.golden_person WHERE golden_id = ?",
        [golden_id],
    ).fetchone()
    programs = _programs(con)
    hardship_facts = _hardship_facts(con, golden_id, features["values"])
    return {
        "golden_id": golden_id,
        "as_of": AS_OF,
        "release_id": RELEASE_ID,
        "feature_set_version": DEFINITION_VERSION,
        "identity_rule_version": identity_rule[0] if identity_rule else "",
        "identity_status": person[2] if person else None,
        "features": features["values"],
        "coverage": features["coverage"],
        "programs": programs,
        "hardship_facts": hardship_facts,
        "rpc_hours": rpc_hours(con),
        "agents": _agents(con, features["values"].get("worst_open_case_id")),
        "preferred_language": person[0] if person else None,
        "needs_certification": _needs_certification(con, golden_id),
        "time_zone_status": person[1] if person else "unknown",
        "national_dncl": features["values"].get("national_dncl_telemarketing_only") is True,
        "internal_do_not_call": features["values"].get("internal_do_not_call") is True,
        "call_outage": _call_outage(con),
        "capacity_note": _capacity_note(con),
        "queue": _queue(con, golden_id),
        "payment_incident": None,
        "test_cell": None,
        "contact_scheduling_enabled": False,
        "attempt_cap": attempt_cap(),
    }


RPC_SQL = """
SELECT contact_hour_local,
       round(100.0 * avg(CASE WHEN rpc_flag THEN 1 ELSE 0 END), 1) AS rpc_rate_pct,
       count(*) AS attempts
FROM contact_history
WHERE coalesce(channel_v2, channel) = 'call'
  AND direction = 'outbound'
  AND contact_ts_local >= TIMESTAMP '2026-09-01'
  AND contact_ts_local < TIMESTAMP '2026-09-28'
  AND contact_hour_local IS NOT NULL
GROUP BY 1
ORDER BY 1
""".strip()


def rpc_hours(con) -> list[dict]:
    rows = con.execute(RPC_SQL).fetchall()
    return [{"hour": int(hour), "rate": float(rate), "attempts": int(n)} for hour, rate, n in rows]


def _programs(con) -> list[dict]:
    path = (DATA / "hardship_programs.csv").as_posix()
    cursor = con.execute(f"SELECT * FROM read_csv_auto('{path}', header=true)")
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _agents(con, case_id: str | None) -> list[dict]:
    path_agents = (DATA / "agents.csv").as_posix()
    path_shifts = (DATA / "agent_shifts.csv").as_posix()
    rows = con.execute(
        f"""
        SELECT a.agent_id, a.languages, a.vulnerable_customer_certified,
               a.current_case_load, a.max_concurrent_cases, a.status,
               s.shift_date, s.start_local, s.end_local, s.absence_flag
        FROM read_csv_auto('{path_shifts}', header=true) s
        JOIN read_csv_auto('{path_agents}', header=true) a ON a.agent_id = s.agent_id
        WHERE s.shift_date = DATE '2026-09-28'
          AND coalesce(a.status, 'active') = 'active'
        """
    ).fetchall()
    continuity = _continuity(con, case_id)
    agents = []
    for agent_id, languages, certified, load, capacity, _status, shift_date, start_local, end_local, absent in rows:
        agents.append(
            {
                "agent_id": agent_id,
                "languages": _languages(languages),
                "certified": _flag(certified),
                "load": None if load is None else int(load),
                "capacity": None if capacity is None else int(capacity),
                "shift_date": str(shift_date),
                "start_local": str(start_local),
                "end_local": str(end_local),
                "absent": _flag(absent),
                "continuity": agent_id == continuity,
            }
        )
    return agents


def _continuity(con, case_id: str | None) -> str | None:
    if not case_id:
        return None
    path = (DATA / "case_assignment_history.csv").as_posix()
    columns = [row[0] for row in con.execute(f"DESCRIBE SELECT * FROM read_csv_auto('{path}', header=true)").fetchall()]
    if "agent_id" not in columns or "case_id" not in columns:
        return None
    order = "assigned_ts" if "assigned_ts" in columns else "case_id"
    found = con.execute(
        f"""
        SELECT agent_id
        FROM read_csv_auto('{path}', header=true)
        WHERE case_id = ?
        ORDER BY {order} DESC
        LIMIT 1
        """,
        [case_id],
    ).fetchone()
    return found[0] if found else None


def _needs_certification(con, golden_id: str) -> bool:
    """The boolean only. The type column is not read."""
    path = (DATA / "customers.csv").as_posix()
    row = con.execute(
        f"""
        SELECT c.vulnerability_flag
        FROM gold.identity_map m
        JOIN read_csv_auto('{path}', header=true) c
          ON c.crm_customer_id = m.source_key
        WHERE m.golden_id = ? AND m.source_system = 'CRM'
        LIMIT 1
        """,
        [golden_id],
    ).fetchone()
    return _flag(row[0]) if row else False


def _hardship_facts(con, golden_id: str, features: dict) -> dict:
    loan = _loan(con, golden_id)
    uses = _uses_12m(con, golden_id, loan["account_key"] if loan else None)
    return {
        "product_type": loan["product_type"] if loan else None,
        "dpd": features.get("max_current_dpd"),
        "months_on_book": loan["months_on_book"] if loan else None,
        "uses_12m": uses,
        "insolvency": features.get("bankruptcy") is True or features.get("consumer_proposal") is True,
        "broken_plan_90d": _broken_90d(con, golden_id),
        "income_evidence": "unknown",
        "hardship_level": _hardship_level(con, features.get("worst_open_case_id")),
        "account_key": loan["account_key"] if loan else None,
    }


def _loan(con, golden_id: str) -> dict | None:
    path = (DATA / "loan_accounts.csv").as_posix()
    row = con.execute(
        f"""
        SELECT a.account_key, l.product_type,
               date_diff('month', l.origination_date, DATE '2026-09-28') AS months_on_book
        FROM gold.person_account_role r
        JOIN gold.account_registry a ON a.account_key = r.account_key
        JOIN read_csv_auto('{path}', header=true) l
          ON l.loan_id = a.account_key
         AND l.snapshot_date = DATE '2026-09-28'
        WHERE r.golden_id = ?
          AND a.family = 'LENDING'
          AND a.is_open
          AND (r.valid_to IS NULL)
        ORDER BY l.dpd DESC NULLS LAST
        LIMIT 1
        """,
        [golden_id],
    ).fetchone()
    if row is None:
        return None
    return {"account_key": row[0], "product_type": row[1], "months_on_book": row[2]}


def _uses_12m(con, golden_id: str, account_key: str | None) -> int | None:
    path = (DATA / "offers.csv").as_posix()
    columns = [row[0] for row in con.execute(f"DESCRIBE SELECT * FROM read_csv_auto('{path}', header=true)").fetchall()]
    if "program_id" not in columns:
        return None
    where = []
    params: list = []
    if "golden_id" in columns:
        where.append("golden_id = ?")
        params.append(golden_id)
    elif account_key and "account_id" in columns:
        where.append("account_id = ?")
        params.append(account_key)
    elif account_key and "loan_id" in columns:
        where.append("loan_id = ?")
        params.append(account_key)
    else:
        return None
    date_col = "offer_date" if "offer_date" in columns else None
    date_sql = ""
    if date_col:
        date_sql = f"AND try_cast({date_col} AS DATE) >= DATE '2025-09-29' AND try_cast({date_col} AS DATE) <= DATE '2026-09-28'"
    count = con.execute(
        f"SELECT count(*) FROM read_csv_auto('{path}', header=true) WHERE {' AND '.join(where)} {date_sql}",
        params,
    ).fetchone()[0]
    return int(count)


def _broken_90d(con, golden_id: str) -> bool:
    count = con.execute(
        """
        SELECT count(*)
        FROM gold.promise_event
        WHERE golden_id = ?
          AND status = 'broken'
          AND resolution_date >= DATE '2026-06-30'
          AND resolution_date <= DATE '2026-09-28'
        """,
        [golden_id],
    ).fetchone()[0]
    return count > 0


def _hardship_level(con, case_id: str | None) -> str | None:
    if not case_id:
        return None
    path = (DATA / "collections_cases.csv").as_posix()
    row = con.execute(
        f"""
        SELECT hardship_flag
        FROM read_csv_auto('{path}', header=true)
        WHERE case_id = ?
        LIMIT 1
        """,
        [case_id],
    ).fetchone()
    if row and _flag(row[0]):
        return "possible"
    return None


def _flag(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"true", "t", "1"}
    return value is True


def _queue(con, golden_id: str) -> str:
    row = con.execute(
        "SELECT representative_case_queue FROM gold.c360_customer WHERE golden_id = ?",
        [golden_id],
    ).fetchone()
    return row[0] if row and row[0] else "collections"


def _call_outage(con) -> bool:
    path = (DATA / "channel_capacity.csv").as_posix()
    row = con.execute(
        f"""
        SELECT coalesce(bool_or(outage_flag), FALSE)
        FROM read_csv_auto('{path}', header=true)
        WHERE date = DATE '2026-09-28' AND channel = 'call'
        """
    ).fetchone()
    return bool(row and row[0])


def _capacity_note(con) -> str:
    if _call_outage(con):
        return "A channel_capacity row for 2026-09-28 marks call capacity in outage."
    return "INC-0923 ended before 28 Sep. No call outage row is set for 2026-09-28."


def _languages(raw) -> list[str]:
    text = "" if raw is None else str(raw).upper()
    found = []
    for code in ("EN", "FR"):
        if code in text:
            found.append(code)
    return found


def open_release():
    return connect()


def dump_hours(con) -> str:
    return json.dumps(rpc_hours(con), ensure_ascii=True)
