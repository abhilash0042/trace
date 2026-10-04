"""Two desks on the published book: ask a question, or open the next step.

Ask runs Layer 2 and returns the SQL it executed. The next step reads one
open file from the published tables and writes the collector brief from
those columns.
"""

from __future__ import annotations

import json
import re
import threading
from datetime import date, timedelta
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from layer2.answer import answer_question
from layer2.connect import AS_OF, DATA, connect
from layer4.card import assemble
from layer4.eligibility import current_version, evaluate
from layer4.load import RPC_SQL, load_context
from layer4.policy import ATTEMPT_QUOTE, ATTEMPT_SOURCE, attempt_cap

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = Path(__file__).resolve().parent
PORT = 8770

COST_SQL = """
SELECT coalesce(channel_v2, channel) AS channel,
       round(sum(contact_cost_cad) / count(*), 2) AS cost_per_contact_cad,
       count(*) AS contacts
FROM contact_history
WHERE coalesce(system_event_type, '') = ''
  AND direction = 'outbound'
  AND contact_ts_local >= TIMESTAMP '2026-09-01'
  AND contact_ts_local < TIMESTAMP '2026-09-28'
GROUP BY 1
ORDER BY 1
""".strip()

_LOCK = threading.Lock()
_CON = None
_DECISION = None


def _plain(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def ask(question: str) -> dict:
    with _LOCK:
        result = answer_question(_CON, question)
    text = (result.sql_or_sources or "").strip()
    is_sql = bool(re.search(r"\bselect\b", text, re.IGNORECASE))
    return {
        "question": question,
        "answer": result.answer,
        "refused": result.refused,
        "sql": text if is_sql else "",
        "source": "" if is_sql else text,
        "columns": result.columns,
        "rows": [[_plain(cell) for cell in row] for row in result.rows[:40]],
        "row_count": len(result.rows),
        "shown": min(len(result.rows), 40),
    }


def _select_golden_id(con) -> str:
    """First open Quebec file the card rules can still call."""
    row = con.execute(
        f"""
        SELECT c.golden_id
        FROM gold.c360_customer c
        JOIN gold.case_registry k ON k.case_id = c.worst_open_case_id
        WHERE c.identity_status = 'crm_anchored'
          AND c.province_code = 'QC'
          AND coalesce(c.cease_contact, false) = false
          AND coalesce(c.deceased, false) = false
          AND coalesce(c.bankruptcy, false) = false
          AND coalesce(c.consumer_proposal, false) = false
          AND c.worst_open_case_id IS NOT NULL
          AND c.time_zone_status = 'known'
          AND k.dpd >= 60
          AND (k.outcome IS NULL OR k.outcome = '')
          AND coalesce(c.attempts_7d, 0) < {attempt_cap()}
          AND (
            SELECT count(*)
            FROM gold.promise_event p
            WHERE p.golden_id = c.golden_id
              AND p.status = 'broken'
              AND p.resolution_date <= DATE '{AS_OF}'
          ) BETWEEN 1 AND 2
        ORDER BY c.golden_id
        LIMIT 1
        """
    ).fetchone()
    if row is None:
        raise RuntimeError("No open file matched the next-step query")
    return row[0]


def _file_row(con, golden_id: str) -> dict:
    customers = (DATA / "customers.csv").as_posix()
    row = con.execute(
        f"""
        SELECT c.preferred_language, c.time_zone, c.time_zone_status, c.province_code,
               c.past_due_cad, c.past_due_usd, c.max_dpd_primary_open, c.attempts_7d,
               c.n_active_plans, c.worst_open_case_id, c.representative_case_queue,
               k.dpd, k.treatment, k.queue,
               cust.preferred_channel, cust.primary_phone_type
        FROM gold.c360_customer c
        JOIN gold.case_registry k ON k.case_id = c.worst_open_case_id
        JOIN gold.identity_map m
          ON m.golden_id = c.golden_id AND m.source_system = 'CRM'
        JOIN read_csv_auto('{customers}', header=true) cust
          ON cust.crm_customer_id = m.source_key
        WHERE c.golden_id = ?
        LIMIT 1
        """,
        [golden_id],
    ).fetchone()
    if row is None:
        raise RuntimeError("The selected file has no customer row")
    keys = (
        "language", "time_zone", "time_zone_status", "province",
        "past_due_cad", "past_due_usd", "customer_dpd", "attempts_7d",
        "active_plans", "case_id", "queue",
        "case_dpd", "treatment", "case_queue",
        "preferred_channel", "phone_type",
    )
    return dict(zip(keys, row))


def _agent_name(con, agent_id: str) -> str:
    path = (DATA / "agents.csv").as_posix()
    row = con.execute(
        f"""
        SELECT agent_display_name
        FROM read_csv_auto('{path}', header=true)
        WHERE agent_id = ?
        """,
        [agent_id],
    ).fetchone()
    return "" if row is None or row[0] is None else str(row[0])


def _costs() -> list[dict]:
    cursor = _CON.execute(COST_SQL)
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, [_plain(cell) for cell in row])) for row in cursor.fetchall()]


def decision_payload() -> dict:
    return _DECISION


def _build_decision() -> dict:
    golden_id = _select_golden_id(_CON)
    ctx = load_context(_CON, golden_id)
    card = assemble(ctx)
    file_row = _file_row(_CON, golden_id)
    hours = ctx.get("rpc_hours") or []
    hour = card["stored"].get("hour")
    picked = next((item for item in hours if hour is not None and int(item["hour"]) == int(hour)), None)
    agent = None
    collector = card["stored"].get("collector_id")
    if collector:
        agent = next((item for item in ctx["agents"] if item["agent_id"] == collector), None)
        if agent is not None:
            agent = dict(agent)
            agent["name"] = _agent_name(_CON, collector)
    return _brief(golden_id, ctx, card, file_row, agent, picked, hours, _costs())


def _brief(golden_id, ctx, card, file_row, agent, picked, hours, costs) -> dict:
    cap = ctx["attempt_cap"]
    used = file_row["attempts_7d"]
    features = ctx["features"]
    as_of = date.fromisoformat(AS_OF)
    window_start = as_of - timedelta(days=6)
    book = _long_date(as_of)
    phone = _phone(file_row["phone_type"])
    spoken = _spoken(hour) if (hour := card["stored"].get("hour")) is not None else ""
    kind = card["stored"].get("action_kind")
    if kind == "call" and agent:
        headline = f"Call their {phone} at {spoken}. You keep this file."
    elif kind == "call":
        headline = f"Call their {phone} at {spoken}. No collector is free, so the file waits."
    else:
        headline = card["title"]
    return {
        "golden_id": golden_id,
        "book_date": book,
        "headline": headline,
        "action": card["do"],
        "policy": f"{ATTEMPT_SOURCE}. {ATTEMPT_QUOTE}",
        "situation": _situation(file_row, features, cap, book, window_start, as_of),
        "why": _why_lines(ctx, file_row, picked, spoken, used, cap, agent),
        "branches": _plain_branches(card["branches"], file_row["preferred_channel"], used, cap),
        "desk": _desk(agent, file_row, spoken, book),
        "hour": hour,
        "hours": hours,
        "costs": costs,
        "rpc_sql": RPC_SQL,
        "cost_sql": COST_SQL,
        "words": _words(),
        "sources": [
            "Amounts, language, province, attempts, and the case id are read from gold.c360_customer.",
            "Days past due on the case, the queue, and the treatment are read from gold.case_registry.",
            "Broken promises are counted from gold.promise_event.",
            "Preferred channel and phone type are read from customers.csv through the CRM identity map. The phone number itself is not shown.",
            "The collector name, shift, languages, and case load are read from agents.csv and agent_shifts.csv for this book date.",
            "The hour table and the cost table are the SQL shown under them, run on contact_history.",
        ],
    }


def _situation(file_row, features, cap, book, window_start, as_of) -> list[dict]:
    used = file_row["attempts_7d"]
    rows = [
        ("Book date", book, "The snapshot this screen is using."),
        ("Case", file_row["case_id"], "The open collections case."),
        ("Province", _province(file_row["province"]), "Province on the customer."),
        ("Time zone", file_row["time_zone"] or "Unknown", "Local time for the call."),
        ("Language", _language(file_row["language"]), "Language on the customer."),
        ("Past due", _money(file_row["past_due_cad"], "CAD") or "None", "Canadian dollars. A US dollar balance is kept separate."),
    ]
    if file_row["past_due_usd"] is not None:
        rows.append(("Past due, USD", _money(file_row["past_due_usd"], "USD"), "Not added to the Canadian amount."))
    rows.extend(
        [
            ("Days late, this case", _blank(file_row["case_dpd"]), "How late the open case is."),
            ("Days late, customer record", _blank(file_row["customer_dpd"]), "Blank stays blank. It is not read as zero."),
            ("Broken promises", _blank(features.get("promise_break_count_prior")), "Promises broken on or before the book date."),
            ("Plans already active", _blank(file_row["active_plans"]), "Payment plans already open on this customer."),
            ("How they asked to be reached", _channel(file_row["preferred_channel"]), "Preferred channel on the customer file."),
            ("Phone to use", _phone(file_row["phone_type"]).capitalize(), "Primary phone type. The digits stay off this screen."),
            (
                "Calls already made",
                f"{_blank(used)} of {cap}",
                f"Outbound calls from {_long_date(window_start)} through {_long_date(as_of)}.",
            ),
            ("Queue", _phrase(file_row["queue"]), "The team the case is filed under."),
            ("Treatment on the case", _phrase(file_row["treatment"]), "The treatment recorded on the case."),
        ]
    )
    return [{"label": label, "value": value, "note": note} for label, value, note in rows]


def _why_lines(ctx, file_row, picked, spoken, used, cap, agent) -> list[str]:
    owed = _money(file_row["past_due_cad"], "CAD") or "no Canadian amount"
    lines = [
        (
            f"Case {file_row['case_id']} is open. It is {_blank(file_row['case_dpd'])} days late, "
            f"and {owed} is unpaid."
        )
    ]
    if file_row["customer_dpd"] is None:
        lines.append("The days-late figure on the customer record is blank, so the screen does not show it as zero.")
    breaks = ctx["features"].get("promise_break_count_prior")
    plans = file_row["active_plans"]
    lines.append(
        f"They have broken {_blank(breaks)} payment promises on or before this date. "
        f"Active payment plans on the file: {_blank(plans)}."
    )
    lines.append(_plan_line(ctx))
    prefer = _channel(file_row["preferred_channel"])
    this_call = "unknown" if used is None else int(used) + 1
    prefer_line = (
        f"They asked to be reached by {prefer}. "
        f"{_blank(used)} of {cap} allowed calls are already used, so this is call {this_call} of {cap}. "
        f"Place it at {spoken}."
    )
    if str(file_row["preferred_channel"] or "").lower() == "email":
        prefer_line += " If nobody answers, stop calling and send the email they asked for."
    elif str(file_row["preferred_channel"] or "").lower() == "sms":
        prefer_line += " If they ask for a text during the call, finish the call, then switch. Do not open a new payment promise."
    else:
        prefer_line += " If nobody answers, stop calling and send email."
    lines.append(prefer_line)
    if picked:
        lines.append(
            f"{spoken} is the hour, among September outbound calls, when the bank most often reached the customer themselves: "
            f"{picked['rate']}% of {picked['attempts']:,} calls."
        )
    if ctx.get("call_outage"):
        lines.append(ctx.get("capacity_note") or "Call capacity is marked in outage on this date.")
    else:
        lines.append("The phone channel is open on this date. You place the call yourself. It is not sent to the automatic dialer.")
    if agent:
        lines.append(
            f"They speak {_language(file_row['language'])}. "
            f"{agent.get('name') or agent['agent_id']} speaks {_language_list(agent['languages'])}. "
            f"The shift covers {spoken}."
        )
    return lines


def _plan_line(ctx) -> str:
    program = current_version(ctx["programs"], "HP-LOAN-RED3")
    facts = ctx["hardship_facts"]
    if program is None:
        return "No reduced-payment programme is in force on this book date."
    status, reason = evaluate(program, facts)
    if status == "eligible":
        return "The reduced-payment programme passes. Offer it before asking for the full amount."
    if reason == "product" and not facts.get("product_type"):
        return (
            "A smaller payment is not offered on this card. "
            "There is no open loan on this file for that programme to apply to."
        )
    if reason == "product":
        return (
            "A smaller payment is not offered on this card. "
            f"The open product is {facts.get('product_type')}, and this programme does not cover it."
        )
    if reason == "insufficient_evidence" and facts.get("dpd") is None:
        return (
            "A smaller payment is not offered on this card. "
            "The programme needs days past due on the customer record, and that field is blank."
        )
    if reason == "insufficient_evidence":
        return "A smaller payment is not offered on this card. A fact the programme requires is missing."
    if reason == "dpd":
        return "A smaller payment is not offered on this card. Days past due are above the programme limit."
    if reason == "broken_plan_90d":
        return "A smaller payment is not offered on this card. A plan was already broken in the last 90 days."
    return "A smaller payment is not offered on this card. The programme check did not pass."


def _plain_branches(branches, preferred, used, cap) -> list[dict]:
    this_call = "unknown" if used is None else int(used) + 1
    rows = []
    for branch in branches:
        key = branch.get("if") or ""
        if key.startswith("No answer, and this was the last"):
            then = f"This is call {this_call} of {cap}, the last one this week. Stop calling and send email."
            if str(preferred or "").lower() == "email":
                then += " That is the channel they asked for."
            rows.append({"when": "If nobody answers", "then": then})
        elif key.startswith("No answer"):
            rows.append({"when": "If nobody answers", "then": "Call again at the next evening hour. Keep the same collector if they are still on shift."})
        elif key.startswith("Hours cut"):
            rows.append({"when": "If they say hours were cut, or money is tight", "then": "Write that down. Do not ask for the full amount first."})
        elif key.startswith("Consumer proposal"):
            rows.append({"when": "If they say stop, or a proposal or bankruptcy has been filed", "then": "Stop. Do not email, text, or try another number. Leave the file with the insolvency queue."})
        elif key.startswith("Customer asks"):
            rows.append({"when": "If they ask for a different channel", "then": "Finish this call, then switch. Do not open a new payment promise."})
        elif key.startswith("Wrong person"):
            rows.append({"when": "If you reach the wrong person, or they refuse the call", "then": "Do not argue. Do not call again today."})
        else:
            rows.append({"when": key, "then": branch.get("title") or ""})
    return rows


def _desk(agent, file_row, spoken, book) -> list[dict]:
    if agent is None:
        return [{
            "label": "Collector",
            "value": "Nobody on this shift",
            "note": f"The file waits on the {_phrase(file_row['queue'])} queue.",
        }]
    name = agent.get("name") or "Name not on the roster"
    start = _clock(agent["start_local"])
    end = _clock(agent["end_local"])
    if agent.get("continuity") is True:
        assignment = "This case was already yours."
    else:
        assignment = "This case was not already yours. You are the first collector on this shift who speaks the language, is working at the call time, and still has room."
    return [
        {"label": "You", "value": name, "note": "The name on the agent roster."},
        {"label": "Staff id", "value": agent["agent_id"], "note": "The id the roster uses for this person."},
        {"label": "Shift", "value": f"{start}–{end} on {book}", "note": f"The call at {spoken} falls inside this shift."},
        {"label": "Languages", "value": _language_list(agent["languages"]), "note": f"The customer speaks {_language(file_row['language'])}."},
        {"label": "Cases you are carrying", "value": f"{agent['load']} of {agent['capacity']}", "note": "Open cases against the maximum this collector can hold."},
        {"label": "Why it is you", "value": assignment, "note": f"The case is filed on the {_phrase(file_row['queue'])} queue. The file stays with you."},
    ]


def _words() -> list[dict]:
    return [
        {"term": "Primary phone", "means": "The main phone on the customer record. This screen shows the type, such as mobile. It does not show the digits."},
        {"term": "Days late", "means": "How many days the payment is overdue. The case has its own count. If the customer record is blank, that blank is kept."},
        {"term": "Broken promise", "means": "A payment they agreed to make, and then did not make, on or before this book date."},
        {"term": "Attempt", "means": "An outbound call in the seven days up to the book date. A call the customer made inbound, and an automatic system row, do not count."},
        {"term": "Right person", "means": "The call reached the customer, not somebody else at the number."},
        {"term": "Preferred channel", "means": "The channel written on the customer file as the one they asked for. The step can still be a call while a call is allowed."},
        {"term": "Queue", "means": "The team the case is filed under."},
        {"term": "Staff id", "means": "The id on the agent roster. The name beside it is the name on that same roster row."},
        {"term": "Shift", "means": "The hours that collector is working on the book date."},
        {"term": "Case load", "means": "How many cases they already have, against the maximum they can hold."},
        {"term": "Dialer", "means": "The automatic calling machine. This instruction is for you to place. It is not sent to that machine."},
    ]


def _phrase(value) -> str:
    if value is None or str(value).strip() == "":
        return "Not recorded"
    return str(value).replace("_", " ").capitalize()


def _channel(value) -> str:
    names = {
        "email": "email",
        "sms": "text message",
        "phone": "phone call",
        "call": "phone call",
        "app": "the bank app",
        "push": "a push notification",
        "letter": "a letter",
    }
    if value is None or str(value).strip() == "":
        return "not recorded"
    return names.get(str(value).lower(), str(value))


def _phone(value) -> str:
    names = {"mobile": "mobile phone", "landline": "landline", "voip": "internet phone"}
    if value is None or str(value).strip() == "":
        return "primary phone"
    return names.get(str(value).lower(), f"{value} phone")


def _language(value) -> str:
    names = {"fr": "French", "en": "English"}
    if value is None or str(value).strip() == "":
        return "Not recorded"
    return names.get(str(value).lower(), str(value))


def _language_list(codes) -> str:
    if not codes:
        return "Not recorded"
    names = [_language(code) for code in codes]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names)


def _province(value) -> str:
    names = {"QC": "Quebec", "ON": "Ontario", "BC": "British Columbia", "AB": "Alberta"}
    if value is None or str(value).strip() == "":
        return "Not recorded"
    code = str(value).upper()
    name = names.get(code)
    return f"{name} ({code})" if name else code


def _money(value, code: str) -> str | None:
    if value is None:
        return None
    return f"{Decimal(str(value)):,.2f} {code}"


def _blank(value) -> str:
    return "Blank" if value is None else str(value)


def _long_date(value: date) -> str:
    return f"{value.day} {value.strftime('%B')} {value.year}"


def _spoken(hour) -> str:
    hour = int(hour)
    suffix = "am" if hour < 12 else "pm"
    clock = hour % 12 or 12
    return f"{clock}:00 {suffix}"


def _clock(value) -> str:
    text = str(value)
    return text[:5] if len(text) >= 5 else text


class Desk(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/decision":
            self._json(decision_payload())
            return
        if path in ("/", "/ask", "/next"):
            self._file(FRONTEND / "index.html", "text/html; charset=utf-8")
            return
        assets = {
            "/src/app.js": "text/javascript; charset=utf-8",
            "/src/model.js": "text/javascript; charset=utf-8",
            "/src/styles.css": "text/css; charset=utf-8",
        }
        if path in assets:
            self._file(FRONTEND / path.lstrip("/"), assets[path])
            return
        self.send_error(404)

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/ask":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
            question = str(body.get("question") or "").strip()
        except json.JSONDecodeError:
            self._json({"error": "The question was not readable."}, 400)
            return
        if not question:
            self._json({"error": "Type a question."}, 400)
            return
        try:
            self._json(ask(question))
        except Exception as exc:
            self._json({"error": str(exc)}, 500)

    def _json(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _file(self, path: Path, content_type: str):
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    global _CON, _DECISION
    _CON = connect()
    _DECISION = _build_decision()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Desk)
    print(f"desk http://127.0.0.1:{PORT}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
