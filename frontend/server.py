"""The collections desk. The page is the new shell; the card is the stored decision.

Ask runs Layer 2 and may quote the stored card. The queue and the case read
the published book. Accept, override, and outcome write the stored item.
"""

from __future__ import annotations

import json
import re
import threading
from datetime import date, timedelta
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from layer2.answer import answer_question
from layer2.connect import AS_OF, DATA, connect
from layer4.accept import DecisionStore
from layer4.card import assemble, override, plate_fields, preview_outcome
from layer4.eligibility import current_version, evaluate
from layer4.load import _rel, list_workable_files, load_context, prepare_desk_tables, rpc_hours, select_workable_golden_id
from layer4.reach import prepare_live_tables
from layer4.policy import attempt_cap
from layer4.quote import answer_from_card

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = Path(__file__).resolve().parent
PORT = 8770

_LOCK = threading.Lock()
_CON = None
_DECISION = None
_OPENED: dict[str, dict] = {}
_CTX = None
_CARD = None
_STORE = None


def _plain(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _card_for_quote() -> dict | None:
    """Layer 2 quotes the sentence on the screen, which is the stored item."""
    gid = None
    if _CARD is not None:
        gid = (_CARD.get("stored") or {}).get("golden_id")
    gid = gid or (_DECISION or {}).get("golden_id")
    stored = _STORE.current(gid) if _STORE is not None and gid else None
    title = ((stored or {}).get("visible") or {}).get("title")
    if title:
        return {"title": title}
    return _CARD


def ask(question: str) -> dict:
    card = _card_for_quote()
    if card is not None:
        quoted = answer_from_card(question, card)
        if quoted is not None:
            return {
                "question": question,
                "answer": quoted,
                "refused": False,
                "sql": "",
                "source": "Stored collector card",
                "columns": [],
                "rows": [],
                "row_count": 0,
                "shown": 0,
            }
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
    """The same workable file the demo publishes."""
    return select_workable_golden_id(con)


def _file_row(con, golden_id: str) -> dict:
    customers = _rel(con, "customers.csv", "desk_customers")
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
        JOIN {customers} cust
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


def _build_decision() -> dict:
    golden_id = _select_golden_id(_CON)
    ctx = load_context(_CON, golden_id)
    card = assemble(ctx)
    file_row = _file_row(_CON, golden_id)
    agent = None
    collector = card["stored"].get("collector_id")
    if collector:
        agent = next((item for item in ctx["agents"] if item["agent_id"] == collector), None)
        if agent is not None:
            agent = dict(agent)
            agent["name"] = _agent_name(_CON, collector)
    return _publish(ctx, card, _brief(golden_id, ctx, card, file_row, agent))


def _publish(ctx: dict, card: dict, payload: dict, *, status: str | None = None) -> dict:
    """Opening a file keeps a stored item. A new status writes that file only."""
    global _CTX, _CARD, _DECISION
    _CTX = ctx
    _CARD = card
    gid = (card.get("stored") or {}).get("golden_id") or payload.get("golden_id")
    existing = _STORE.current(gid) if _STORE is not None and gid else None
    if status is None and existing is not None:
        payload = _apply_stored(payload, existing)
    else:
        written = status or "composed"
        if _STORE is not None:
            _STORE.remember(card, written)
        payload = dict(payload)
        payload["status"] = written
    _DECISION = payload
    if gid:
        _OPENED[gid] = payload
    return payload


def _apply_stored(payload: dict, stored: dict) -> dict:
    visible = stored.get("visible") or {}
    merged = dict(payload)
    merged["status"] = stored.get("status") or "composed"
    for key in ("title", "do", "reach", "you", "branches", "rules", "policy"):
        if key in visible:
            merged[key] = visible[key]
    merged["headline"] = merged.get("title")
    merged["action"] = merged.get("do")
    if isinstance(visible.get("why"), str):
        merged["card_why"] = visible["why"]
    return merged


def decision_payload() -> dict:
    if not _DECISION:
        return {"error": "No card is composed."}
    payload = dict(_DECISION)
    gid = payload.get("golden_id")
    stored = _STORE.current(gid) if _STORE is not None and gid else None
    if stored:
        payload = _apply_stored(payload, stored)
    elif "status" not in payload:
        payload["status"] = "composed"
    return payload


def work_list() -> dict:
    rows = list_workable_files(_CON)
    stored = _STORE.items() if _STORE is not None else {}
    current_id = (_DECISION or {}).get("golden_id")
    files = []
    for row in rows:
        item = {key: _plain(value) for key, value in row.items()}
        gid = item.get("golden_id")
        record = stored.get(gid) or {}
        visible = record.get("visible") or {}
        if record:
            item["status"] = record.get("status") or "composed"
        elif gid == current_id:
            item["status"] = "composed"
        else:
            item["status"] = "ready"
        item["action_kind"] = (record.get("stored") or {}).get("action_kind")
        item["title"] = visible.get("title") or ""
        item["do"] = visible.get("do") or ""
        item["reach"] = visible.get("reach") or ""
        item["you"] = visible.get("you") or ""
        item["branches"] = visible.get("branches") or []
        item["why"] = visible.get("why") or ""
        item["rules"] = visible.get("rules") or ""
        item["policy"] = visible.get("policy") or ""
        item["attempt_cap"] = int(attempt_cap())
        files.append(item)
    return {"as_of": AS_OF, "files": files}


def open_decision(golden_id: str) -> dict:
    global _DECISION
    if not re.fullmatch(r"[A-Za-z0-9_-]+", golden_id or ""):
        return {"error": "That file id is not usable."}
    if _DECISION and _DECISION.get("golden_id") == golden_id:
        return decision_payload()
    cached = _OPENED.get(golden_id)
    if cached is not None:
        _DECISION = cached
        return decision_payload()
    ctx = load_context(_CON, golden_id)
    existing = _STORE.current(golden_id) if _STORE is not None else None
    if existing is not None:
        hour = (existing.get("stored") or {}).get("hour")
        if hour is not None:
            ctx["forced_hour"] = int(hour)
    card = assemble(ctx)
    file_row = _file_row(_CON, golden_id)
    agent = None
    collector = card["stored"].get("collector_id")
    if collector:
        agent = next((item for item in ctx["agents"] if item["agent_id"] == collector), None)
        if agent is not None:
            agent = dict(agent)
            agent["name"] = _agent_name(_CON, collector)
    return _publish(ctx, card, _brief(golden_id, ctx, card, file_row, agent))


def _brief(golden_id, ctx, card, file_row, agent) -> dict:
    cap = ctx["attempt_cap"]
    used = file_row["attempts_7d"]
    features = ctx["features"]
    as_of = date.fromisoformat(AS_OF)
    window_start = as_of - timedelta(days=6)
    book = _long_date(as_of)
    spoken = _spoken(hour) if (hour := card["stored"].get("hour")) is not None else ""
    visible = plate_fields(card)
    return {
        "golden_id": golden_id,
        "book_date": book,
        "headline": visible["title"],
        "action": visible["do"],
        "do": visible["do"],
        "reach": visible["reach"],
        "you": visible["you"],
        "title": visible["title"],
        "policy": visible["policy"],
        "situation": _situation(file_row, features, cap, book, window_start, as_of),
        "why": [visible["why"], visible["rules"], _plan_line(ctx)],
        "branches": visible["branches"],
        "desk": _desk(agent, file_row, spoken, book),
        "hour": hour,
        "release_id": card["stored"].get("release_id"),
        "feature_set_version": card["stored"].get("feature_set_version"),
        "identity_rule_version": card["stored"].get("identity_rule_version"),
        "words": _words(),
        "sources": [
            "Amounts, language, province, attempts, and the case id are read from gold.c360_customer.",
            "Days past due on the case, the queue, and the treatment are read from gold.case_registry.",
            "Broken promises are counted from gold.promise_event.",
            "Preferred channel and phone type are read from customers.csv through the CRM identity map. The phone number itself is not shown.",
            "The collector name, shift, languages, and case load are read from agents.csv and agent_shifts.csv for this book date.",
            "The reach hour is the top September evening right-party hour. That rate is not printed on the card.",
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


def accept_decision() -> dict:
    if _CARD is None or _STORE is None:
        return {"error": "No card is composed."}
    result = _STORE.accept(_CARD)
    title = _CARD["title"]
    return {
        "changed": True,
        "status": result.get("status"),
        "message": "Accepted. This card is not on the dialer.",
        "title": title,
        **plate_fields(_CARD),
    }


def override_decision(body: dict) -> dict:
    if _CARD is None or _CTX is None or _STORE is None:
        return {"error": "No card is composed."}
    reason = str(body.get("reason") or "")
    if not reason.strip():
        return {"changed": False, "message": "A reason is required. The card did not change.", "title": _CARD["title"]}
    line = str(body.get("line") or "reach")
    value = str(body.get("value") or "")
    if line == "reach" and not value.strip():
        return {"changed": False, "message": "The reach line needs an hour. The card did not change.", "title": _CARD["title"]}
    updated = override(_CARD, _CTX, line, value, reason)
    if updated is _CARD:
        return {"changed": False, "message": "A reason is required. The card did not change.", "title": _CARD["title"]}
    _publish(_CTX, updated, _brief_from_current(updated), status="replaced")
    return {
        "changed": True,
        "message": updated["reach"] or updated["title"],
        **plate_fields(updated),
    }


def outcome_decision(body: dict) -> dict:
    global _CTX
    if _CTX is None or _STORE is None:
        return {"error": "No card is composed."}
    heard = str(body.get("heard") or "")
    updated, moved = preview_outcome(_CTX, heard)
    if _CARD is not None:
        updated["stored"]["previous_title"] = _CARD.get("title")
    _CTX = moved
    _publish(_CTX, updated, _brief_from_current(updated), status="replaced")
    return {"changed": True, "message": updated["title"], **plate_fields(updated)}


def _brief_from_current(card: dict) -> dict:
    payload = dict(_DECISION or {})
    visible = plate_fields(card)
    payload.update(visible)
    payload["headline"] = visible["title"]
    payload["action"] = visible["do"]
    payload["why"] = [visible["why"], visible["rules"], _plan_line(_CTX)]
    payload["branches"] = visible["branches"]
    payload["hour"] = card["stored"].get("hour")
    return payload


class Desk(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/decision":
            gid = (parse_qs(parsed.query).get("golden_id") or [None])[0]
            with _LOCK:
                if gid:
                    try:
                        payload = open_decision(str(gid))
                    except Exception as exc:
                        self._json({"error": str(exc)}, 500)
                        return
                    status = 400 if payload.get("error") and "golden_id" not in payload else 200
                    self._json(payload, status)
                    return
                self._json(decision_payload())
            return
        if path == "/api/work":
            with _LOCK:
                try:
                    self._json(work_list())
                except Exception as exc:
                    self._json({"error": str(exc), "files": []}, 500)
            return
        if path in ("/", "/ask", "/next"):
            self._file(FRONTEND / "index.html", "text/html; charset=utf-8")
            return
        if self._asset(path):
            return
        self.send_error(404)

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/decision/accept":
            with _LOCK:
                self._json(accept_decision())
            return
        if path == "/api/decision/override":
            body = self._body()
            if body is None:
                return
            with _LOCK:
                self._json(override_decision(body))
            return
        if path == "/api/decision/outcome":
            body = self._body()
            if body is None:
                return
            with _LOCK:
                self._json(outcome_decision(body))
            return
        if path != "/api/ask":
            self.send_error(404)
            return
        body = self._body()
        if body is None:
            return
        question = str(body.get("question") or "").strip()
        if not question:
            self._json({"error": "Type a question."}, 400)
            return
        try:
            self._json(ask(question))
        except Exception as exc:
            self._json({"error": str(exc)}, 500)

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._json({"error": "The request was not readable."}, 400)
            return None
        if not isinstance(body, dict):
            self._json({"error": "The request was not readable."}, 400)
            return None
        return body

    def _asset(self, path: str) -> bool:
        if not path.startswith("/src/"):
            return False
        name = path[len("/src/") :]
        if not name or ".." in name or "/" in name:
            return False
        root = (FRONTEND / "src").resolve()
        candidate = (root / name).resolve()
        if candidate.parent != root or not candidate.is_file():
            return False
        kind = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}.get(candidate.suffix)
        if kind is None:
            return False
        self._file(candidate, kind)
        return True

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
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def main():
    global _CON, _DECISION, _STORE
    _CON = connect()
    prepare_live_tables(_CON)
    prepare_desk_tables(_CON)
    rpc_hours(_CON)
    _STORE = DecisionStore(ROOT / "out" / "features" / "feature_set_v1" / "store")
    _DECISION = _build_decision()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Desk)
    print(f"desk http://127.0.0.1:{PORT}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
