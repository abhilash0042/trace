"""Load one customer's decision context from the published release."""

from __future__ import annotations

import json
from pathlib import Path

from layer2.connect import AS_OF, DATA, connect
from layer2.gold import province_expr
from layer3.definitions import DEFINITION_VERSION, RELEASE_ID, compute_features, prior_break_predicate
from layer4.policy import attempt_cap

ROOT = Path(__file__).resolve().parents[1]
_desk_ready: set[int] = set()


def prepare_desk_tables(con) -> None:
    """Keep the columns a file open looks up. The click should not re-read the raw files."""
    data = DATA.as_posix()
    specs = (
        (
            "desk_customers",
            "customers.csv",
            "crm_customer_id, preferred_contact_window_start, preferred_contact_window_end, vulnerability_flag, preferred_channel, primary_phone_type",
            "",
        ),
        (
            "desk_model_scores",
            "model_scores.csv",
            "model_name, crm_customer_id, case_id, score_band, score_date",
            "WHERE model_name IN ('ptp_break', 'self_cure')",
        ),
        (
            "desk_loans",
            "loan_accounts.csv",
            "loan_id, product_type, origination_date, snapshot_date, dpd",
            "",
        ),
        (
            "desk_deposits",
            "deposit_accounts.csv",
            "deposit_account_id, snapshot_date, product_type, payroll_delay_days, payroll_deposit_flag",
            "",
        ),
        (
            "desk_cases",
            "collections_cases.csv",
            "case_id, hardship_flag",
            "",
        ),
        (
            "desk_assignments",
            "case_assignment_history.csv",
            "case_id, agent_id, assigned_ts",
            "",
        ),
        (
            "desk_promises",
            "promises_to_pay.csv",
            "crm_customer_id, ptp_status, ptp_due_date",
            "",
        ),
    )
    for table, filename, columns, where in specs:
        con.execute(
            f"""
            CREATE OR REPLACE TEMP TABLE {table} AS
            SELECT {columns}
            FROM read_csv_auto('{data}/{filename}', header=true)
            {where}
            """
        )
    _desk_ready.add(id(con))


def _rel(con, filename: str, table: str) -> str:
    if id(con) in _desk_ready:
        return table
    path = (DATA / filename).as_posix()
    return f"read_csv_auto('{path}', header=true)"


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
    hours = rpc_hours(con)
    scores = _reach_scores(con, golden_id)
    banks = _bank_scores(con, golden_id, features["values"].get("worst_open_case_id"))
    window = _preferred_window(con, golden_id)
    promise = _promise_state(con, golden_id)
    last = _last_call(con, features["values"].get("worst_open_case_id"))
    agents = _agents(con, features["values"].get("worst_open_case_id"))
    certified = _needs_certification(con, golden_id)
    outage = _call_outage(con)
    queue = _queue(con, golden_id)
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
        "rpc_hours": hours,
        "reach_scores": scores,
        "bank_scores": banks,
        "preferred_window": window,
        "promise_state": promise,
        "last_call": last,
        "agents": agents,
        "preferred_language": person[0] if person else None,
        "needs_certification": certified,
        "time_zone_status": person[1] if person else "unknown",
        "national_dncl": features["values"].get("national_dncl_telemarketing_only") is True,
        "internal_do_not_call": features["values"].get("internal_do_not_call") is True,
        "call_outage": outage,
        "capacity_note": _capacity_note(con),
        "queue": queue,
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


def _bank_scores(con, golden_id: str, case_id: str | None) -> dict:
    """The bank's scores, kept where they beat a model we can train honestly.

    ptp_break scores 0.71; our version only beats it with the promise amount, and promises
    recorded at exactly the overdue balance are kept 98% of the time. self_cure separates
    customers who pay with no contact at all.
    """
    source = _rel(con, "model_scores.csv", "desk_model_scores")
    row = con.execute(
        "SELECT source_key FROM gold.identity_map WHERE golden_id = ? AND source_system = 'CRM' LIMIT 1",
        [golden_id],
    ).fetchone()
    cust = row[0] if row else None
    out = {}
    if cust:
        found = con.execute(
            f"""
            SELECT score_band FROM (
                SELECT score_band, score_date
                FROM {source}
                WHERE model_name = 'ptp_break' AND crm_customer_id = ?
            ) ORDER BY score_date DESC LIMIT 1
            """,
            [cust],
        ).fetchone()
        if found:
            out["ptp_break_band"] = found[0]
    if case_id:
        found = con.execute(
            f"""
            SELECT score_band FROM (
                SELECT score_band, score_date
                FROM {source}
                WHERE model_name = 'self_cure' AND case_id = ?
            ) ORDER BY score_date DESC LIMIT 1
            """,
            [case_id],
        ).fetchone()
        if found:
            out["self_cure_band"] = found[0]
    return out


def _preferred_window(con, golden_id: str) -> dict | None:
    """The hours the customer asked to be contacted. Two thirds of customers have one."""
    source = _rel(con, "customers.csv", "desk_customers")
    row = con.execute(
        f"""
        SELECT c.preferred_contact_window_start, c.preferred_contact_window_end
        FROM gold.identity_map m
        JOIN {source} c ON c.crm_customer_id = m.source_key
        WHERE m.golden_id = ? AND m.source_system = 'CRM'
        LIMIT 1
        """,
        [golden_id],
    ).fetchone()
    if row is None or row[0] is None or row[1] is None:
        return None
    return {"start": row[0].hour, "end": row[1].hour}


def _promise_state(con, golden_id: str) -> dict:
    """What is open today. A due date still ahead is a reminder; a broken promise is a call."""
    source = _rel(con, "promises_to_pay.csv", "desk_promises")
    row = con.execute(
        f"""
        SELECT count(*) AS open_ahead, min(try_cast(p.ptp_due_date AS DATE)) AS next_due
        FROM gold.identity_map m
        JOIN {source} p ON p.crm_customer_id = m.source_key
        WHERE m.golden_id = ? AND m.source_system = 'CRM'
          AND p.ptp_status = 'open' AND try_cast(p.ptp_due_date AS DATE) >= DATE '{AS_OF}'
        """,
        [golden_id],
    ).fetchone()
    return {
        "open_ahead": int(row[0] or 0),
        "next_due": None if row[1] is None else str(row[1]),
    }


def _last_call(con, case_id: str | None) -> str:
    from layer4.brief import brief_for_case

    return brief_for_case(con, case_id)


def _reach_scores(con, golden_id: str) -> list[dict] | None:
    """Per-hour right-party probabilities. None when no model is trained yet."""
    from layer4.reach import score_hours

    return score_hours(con, golden_id)


_rpc_cache: dict[int, list[dict]] = {}


def rpc_hours(con) -> list[dict]:
    cached = _rpc_cache.get(id(con))
    if cached is not None:
        return cached
    rows = con.execute(RPC_SQL).fetchall()
    cached = [{"hour": int(hour), "rate": float(rate), "attempts": int(n)} for hour, rate, n in rows]
    _rpc_cache[id(con)] = cached
    return cached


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
               a.skill_early_stage, a.skill_mid_stage, a.skill_late_stage, a.skill_hardship,
               s.shift_date, s.start_local, s.end_local, s.absence_flag
        FROM read_csv_auto('{path_shifts}', header=true) s
        JOIN read_csv_auto('{path_agents}', header=true) a ON a.agent_id = s.agent_id
        WHERE s.shift_date = DATE '2026-09-28'
          AND coalesce(a.status, 'active') = 'active'
        """
    ).fetchall()
    continuity = _continuity(con, case_id)
    agents = []
    for (agent_id, languages, certified, load, capacity, _status, early, mid, late, hardship,
         shift_date, start_local, end_local, absent) in rows:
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
                "skill_early": int(early or 0),
                "skill_mid": int(mid or 0),
                "skill_late": int(late or 0),
                "skill_hardship": int(hardship or 0),
            }
        )
    return agents


def _continuity(con, case_id: str | None) -> str | None:
    if not case_id:
        return None
    if id(con) in _desk_ready:
        found = con.execute(
            """
            SELECT agent_id
            FROM desk_assignments
            WHERE case_id = ?
            ORDER BY assigned_ts DESC
            LIMIT 1
            """,
            [case_id],
        ).fetchone()
        return found[0] if found else None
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
    source = _rel(con, "customers.csv", "desk_customers")
    row = con.execute(
        f"""
        SELECT c.vulnerability_flag
        FROM gold.identity_map m
        JOIN {source} c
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
        "late_payroll": _late_payroll(con, golden_id),
        "account_key": loan["account_key"] if loan else None,
    }


def _loan(con, golden_id: str) -> dict | None:
    source = _rel(con, "loan_accounts.csv", "desk_loans")
    row = con.execute(
        f"""
        SELECT a.account_key, l.product_type,
               date_diff('month', l.origination_date, DATE '2026-09-28') AS months_on_book
        FROM gold.person_account_role r
        JOIN gold.account_registry a ON a.account_key = r.account_key
        JOIN {source} l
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
    source = _rel(con, "collections_cases.csv", "desk_cases")
    row = con.execute(
        f"""
        SELECT hardship_flag
        FROM {source}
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


def _workable_where() -> str:
    """Files the desk may open. The break count uses the shared prior-break predicate."""
    pred = prior_break_predicate("p", AS_OF)
    province = province_expr("c.province_code")
    return f"""
c.identity_status = 'crm_anchored'
  AND {province} = 'QC'
  AND c.cease_contact IS NOT TRUE
  AND c.deceased IS NOT TRUE
  AND c.bankruptcy IS NOT TRUE
  AND c.consumer_proposal IS NOT TRUE
  AND c.worst_open_case_id IS NOT NULL
  AND c.time_zone_status = 'known'
  AND (
    SELECT count(*)
    FROM gold.promise_event p
    WHERE p.golden_id = c.golden_id
      AND {pred}
  ) BETWEEN 1 AND 2
  AND coalesce(c.attempts_7d, 0) < {int(attempt_cap())}
""".strip()


def workable_file_sql() -> str:
    """The first live file. The same predicate as promise_break_count_prior."""
    return f"""
SELECT c.golden_id
FROM gold.c360_customer c
WHERE {_workable_where()}
ORDER BY c.golden_id
LIMIT 1
""".strip()


def workable_files_sql() -> str:
    """Every live file, in the same order, without the one-row limit."""
    pred = prior_break_predicate("p", AS_OF)
    province = province_expr("c.province_code")
    customers = (DATA / "customers.csv").as_posix()
    return f"""
SELECT c.golden_id,
       c.worst_open_case_id AS case_id,
       {province} AS province,
       c.past_due_cad,
       c.max_dpd_primary_open AS customer_dpd,
       k.dpd AS case_dpd,
       coalesce(c.attempts_7d, 0) AS attempts_7d,
       c.preferred_language AS language,
       c.time_zone,
       c.n_active_plans AS active_plans,
       c.representative_case_queue AS queue,
       k.treatment,
       (
         SELECT any_value(cust.preferred_channel)
         FROM gold.identity_map m
         JOIN read_csv_auto('{customers}', header=true) cust
           ON cust.crm_customer_id = m.source_key
         WHERE m.golden_id = c.golden_id AND m.source_system = 'CRM'
       ) AS preferred_channel,
       (
         SELECT count(*)
         FROM gold.promise_event p
         WHERE p.golden_id = c.golden_id
           AND {pred}
       ) AS breaks
FROM gold.c360_customer c
LEFT JOIN (
  SELECT case_id, any_value(dpd) AS dpd, any_value(treatment) AS treatment
  FROM gold.case_registry
  GROUP BY 1
) k ON k.case_id = c.worst_open_case_id
WHERE {_workable_where()}
ORDER BY c.golden_id
""".strip()


def select_workable_golden_id(con) -> str:
    row = con.execute(workable_file_sql()).fetchone()
    if row is None:
        raise RuntimeError("No open file matched the next-step query")
    return row[0]


def list_workable_files(con) -> list[dict]:
    rows = con.execute(workable_files_sql()).fetchall()
    keys = (
        "golden_id",
        "case_id",
        "province",
        "past_due_cad",
        "customer_dpd",
        "case_dpd",
        "attempts_7d",
        "language",
        "time_zone",
        "active_plans",
        "queue",
        "treatment",
        "preferred_channel",
        "breaks",
    )
    cap = int(attempt_cap())
    listed = []
    for row in rows:
        item = dict(zip(keys, row))
        item["attempt_cap"] = cap
        listed.append(item)
    return listed


def _late_payroll(con, golden_id: str) -> bool:
    """Payroll more than 7 days late on the chequing snapshot. A missing note is not required."""
    if id(con) in _desk_ready:
        row = con.execute(
            """
            SELECT max(try_cast(d.payroll_delay_days AS INTEGER))
            FROM gold.person_account_role r
            JOIN desk_deposits d
              ON cast(d.deposit_account_id AS VARCHAR) = cast(r.account_key AS VARCHAR)
            WHERE r.golden_id = ?
              AND try_cast(d.snapshot_date AS DATE) = DATE '2026-09-28'
              AND lower(cast(d.product_type AS VARCHAR)) = 'chequing'
              AND lower(cast(d.payroll_deposit_flag AS VARCHAR)) IN ('true', 't', '1')
              AND r.valid_to IS NULL
            """,
            [golden_id],
        ).fetchone()
        days = row[0] if row else None
        return days is not None and int(days) > 7
    path = (DATA / "deposit_accounts.csv").as_posix()
    columns = [row[0] for row in con.execute(f"DESCRIBE SELECT * FROM read_csv_auto('{path}', header=true)").fetchall()]
    if not {"payroll_delay_days", "payroll_deposit_flag", "snapshot_date", "product_type"} <= set(columns):
        return False
    id_col = next((name for name in ("account_id", "deposit_account_id") if name in columns), None)
    if id_col is None:
        return False
    row = con.execute(
        f"""
        SELECT max(try_cast(d.payroll_delay_days AS INTEGER))
        FROM gold.person_account_role r
        JOIN read_csv_auto('{path}', header=true) d
          ON cast(d.{id_col} AS VARCHAR) = cast(r.account_key AS VARCHAR)
        WHERE r.golden_id = ?
          AND try_cast(d.snapshot_date AS DATE) = DATE '{AS_OF}'
          AND lower(cast(d.product_type AS VARCHAR)) = 'chequing'
          AND lower(cast(d.payroll_deposit_flag AS VARCHAR)) IN ('true', 't', '1')
          AND r.valid_to IS NULL
        """,
        [golden_id],
    ).fetchone()
    days = row[0] if row else None
    return days is not None and int(days) > 7


def open_release():
    return connect()


def dump_hours(con) -> str:
    return json.dumps(rpc_hours(con), ensure_ascii=True)
