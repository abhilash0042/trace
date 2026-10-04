"""One instruction. Gate, then action, then contact, then route, then branches."""

from __future__ import annotations

import copy

from layer3.contracts import validate_card
from layer4.eligibility import best_offer, terms
from layer4.policy import (
    ATTEMPT_QUOTE,
    ATTEMPT_SOURCE,
    HARDSHIP_POLICY,
    HOLD_SOURCE,
    UNLINKED_CASES,
    UNLINKED_OVERDUE_CAD,
    attempt_cap,
)

BREAKS_FOR_WAIT = 3


def assemble(ctx: dict) -> dict:
    """Fill the card. A later step cannot put a call back on a hold."""
    if _stopped(ctx):
        return _finish(hold_card(ctx, _stop_name(ctx)))
    action = _action(ctx)
    if action["kind"] == "wait":
        return _finish(wait_card(ctx))
    if action["kind"] == "incident_hold":
        return _finish(incident_card(ctx, action["event_id"]))
    hour = ctx.get("forced_hour")
    if hour is None:
        hour = pick_evening_hour(ctx.get("rpc_hours") or [])
    channel = _channel(ctx, hour)
    agent = None
    if channel == "call":
        agent = agent_for(ctx, hour)
    return _finish(_live_card(ctx, action, channel, hour, agent))


def hold_card(ctx: dict, because: str) -> dict:
    card = _shell(ctx, "hold")
    card["title"] = "Hold. Do not call. Leave the file."
    card["do"] = "Stop. No email, no SMS, no other number."
    card["reach"] = ""
    card["you"] = "Insolvency queue. Nobody calls this file."
    card["branches"] = []
    card["why"] = _why(ctx, include_money=True)
    card["rules"] = f"{because}. National DNCL did not create this hold."
    card["policy"] = HOLD_SOURCE
    card["stored"]["policy_version"] = HOLD_SOURCE
    return card


def wait_card(ctx: dict) -> dict:
    card = _shell(ctx, "wait")
    card["title"] = "Wait. Do not call. No agent today."
    card["do"] = "Do not start a dial sequence."
    card["reach"] = ""
    card["you"] = "No agent today."
    card["branches"] = [
        {
            "if": "They call in",
            "title": "Open the plan. Do not start a dial sequence.",
            "do": "Open the plan. Do not place a call.",
            "reach": "",
            "you": "No agent today.",
        }
    ]
    card["why"] = _why(ctx, include_money=True)
    card["rules"] = f"Repeated broken promises. {ATTEMPT_QUOTE} Not for the dialer."
    card["policy"] = ATTEMPT_SOURCE
    card["stored"]["policy_version"] = ATTEMPT_SOURCE
    return card


def incident_card(ctx: dict, event_id: str) -> dict:
    card = _shell(ctx, "hold")
    card["title"] = "Hold for review. Do not call."
    card["do"] = "Hold the file for the payment incident. Do not mark it paid."
    card["reach"] = ""
    card["you"] = "Payments queue. No collector."
    card["branches"] = []
    card["why"] = _why(ctx, include_money=True)
    card["rules"] = f"{event_id} is a reviewed hold. The account is not marked paid."
    card["policy"] = event_id
    card["stored"]["policy_version"] = event_id
    return card


def disclose(ctx: dict, heard: str) -> dict:
    """A live disclosure replaces the card before the next sentence about payment."""
    if heard.strip().lower() in {"consumer proposal", "bankruptcy", "cease", "proposal filed"}:
        return _finish(hold_card(ctx, "Consumer proposal, bankruptcy, or cease"))
    return assemble(ctx)


def override(card: dict, ctx: dict, line: str, value: str, reason: str | None) -> dict:
    """No reason leaves the card. A legal change refills the later lines."""
    if reason is None or not str(reason).strip():
        return card
    reason = str(reason).strip()
    if line == "reach" and _asked_hour(value) == 9:
        if agent_for(ctx, 9) is None:
            kept = copy.deepcopy(card)
            kept["reach"] = _unstaffed(card.get("reach") or "")
            kept["stored"]["override_line"] = "reach"
            kept["stored"]["override_reason"] = reason
            return _finish(kept)
        moved = dict(ctx)
        moved["forced_hour"] = 9
        rebuilt = assemble(moved)
        rebuilt["stored"]["override_line"] = "reach"
        rebuilt["stored"]["override_reason"] = reason
        return rebuilt
    if line == "you":
        match = next((agent for agent in ctx.get("agents") or [] if agent["agent_id"] == value), None)
        hour = (card.get("stored") or {}).get("hour")
        legal = (
            match is not None
            and covers(match, hour or 0)
            and not (ctx.get("needs_certification") and not match.get("certified"))
        )
        if not legal:
            kept = copy.deepcopy(card)
            kept["rules"] = (card.get("rules") or "") + " The transfer needs the certification and the shift."
            kept["stored"]["override_line"] = "you"
            kept["stored"]["override_reason"] = reason
            return _finish(kept)
        moved = copy.deepcopy(card)
        moved["you"] = f"Transfer to {match['agent_id']}. They are on this shift. Stay on the file."
        moved["stored"]["collector_id"] = match["agent_id"]
        moved["stored"]["override_line"] = "you"
        moved["stored"]["override_reason"] = reason
        return _finish(moved)
    if line == "do" and "hold" in value.lower():
        held = hold_card(ctx, "The collector placed a hold")
        held["stored"]["override_line"] = "do"
        held["stored"]["override_reason"] = reason
        return _finish(held)
    kept = copy.deepcopy(card)
    kept["stored"]["override_line"] = line
    kept["stored"]["override_reason"] = reason
    return _finish(kept)


def pick_evening_hour(rows: list[dict]) -> int:
    if not rows:
        raise ValueError("the September right-party table is empty")
    evening = [row for row in rows if 17 <= int(row["hour"]) <= 20]
    pool = evening or rows
    best = max(pool, key=lambda row: (float(row["rate"]), int(row["hour"])))
    return int(best["hour"])


def agent_for(ctx: dict, hour: int) -> dict | None:
    language = _language_code(ctx.get("preferred_language"))
    matches = []
    for agent in ctx.get("agents") or []:
        if agent.get("absent"):
            continue
        if str(agent.get("shift_date")) != ctx["as_of"]:
            continue
        if not covers(agent, hour):
            continue
        if agent.get("load") is None or agent.get("capacity") is None:
            continue
        if agent["load"] >= agent["capacity"]:
            continue
        languages = agent.get("languages") or []
        if language and languages and language not in languages:
            continue
        if ctx.get("needs_certification") and not agent.get("certified"):
            continue
        matches.append(agent)
    matches.sort(key=lambda agent: (0 if agent.get("continuity") else 1, agent["agent_id"]))
    return matches[0] if matches else None


def covers(agent: dict, hour: int) -> bool:
    start = _minutes(agent.get("start_local"))
    end = _minutes(agent.get("end_local"))
    if start is None or end is None:
        return False
    minute = int(hour) * 60
    return start <= minute < end


def _action(ctx: dict) -> dict:
    offer = best_offer(ctx.get("programs") or [], ctx.get("hardship_facts") or {})
    if offer is not None:
        return {"kind": "offer", "program": offer}
    breaks = (ctx.get("features") or {}).get("promise_break_count_prior") or 0
    if breaks >= BREAKS_FOR_WAIT:
        return {"kind": "wait"}
    incident = ctx.get("payment_incident")
    if incident and incident.get("cited"):
        return {"kind": "incident_hold", "event_id": incident["event_id"]}
    return {"kind": "contact"}


def _channel(ctx: dict, hour: int) -> str:
    attempts = (ctx.get("features") or {}).get("outbound_attempts_7d")
    cap = attempt_cap()
    if attempts is None or attempts >= cap:
        return "email"
    if ctx.get("internal_do_not_call") is True:
        return "email"
    if ctx.get("call_outage"):
        return "email"
    if hour is None:
        return "email"
    return "call"


def _live_card(ctx: dict, action: dict, channel: str, hour: int, agent: dict | None) -> dict:
    kind = "email" if channel == "email" else "call"
    card = _shell(ctx, kind)
    program = action.get("program")
    offer_bits = terms(program) if program else None
    cap = attempt_cap()
    attempts = (ctx.get("features") or {}).get("outbound_attempts_7d")
    card["do"] = _do_line(offer_bits, action["kind"])
    card["policy"] = _policy_line(offer_bits)
    card["stored"]["policy_version"] = card["policy"]
    card["why"] = _why(ctx, include_money=True)
    card["rules"] = _rules(ctx, attempts, cap)
    if channel == "email":
        card["title"] = _email_title(offer_bits)
        card["reach"] = _email_reach(attempts, cap)
        card["you"] = "No collector. Email does not need an agent."
        card["branches"] = _email_branches()
        card["stored"]["hour"] = None
        card["stored"]["collector_id"] = None
        return card
    label = "label" if ctx.get("time_zone_status") != "known" else "local"
    card["title"] = _call_title(offer_bits, hour, agent)
    card["reach"] = _call_reach(attempts, cap, hour, label)
    if agent is None:
        queue = ctx.get("queue") or "collections"
        card["you"] = f"The {queue} queue. No agent is on this shift."
        card["stored"]["collector_id"] = None
        if ctx.get("needs_certification"):
            card["you"] = "Wait for a certified collector. No agent today."
    else:
        card["you"] = _you_line(agent, ctx.get("needs_certification"), offer_bits)
        card["stored"]["collector_id"] = agent["agent_id"]
    card["stored"]["hour"] = hour
    card["branches"] = _call_branches(ctx, offer_bits, attempts, cap, hour, agent)
    return card


def _call_branches(ctx, offer_bits, attempts, cap, hour, agent) -> list[dict]:
    next_attempt = None if attempts is None else attempts + 1
    branches = []
    if next_attempt is not None and next_attempt < cap:
        branches.append(
            {
                "if": "No answer, and attempts remain",
                "title": "Same plan. Next evening hour.",
                "do": _do_line(offer_bits, "offer" if offer_bits else "contact"),
                "reach": f"Primary phone · next evening hour · attempt {next_attempt + 1} of {cap}. Not for the dialer.",
                "you": _same_agent(agent),
            }
        )
    if next_attempt is not None and next_attempt >= cap:
        branches.append(
            {
                "if": "No answer, and this was the last attempt in the cap",
                "title": "Stop calling. Send the reminder by email.",
                "do": "Send the reminder. Take the file off the dial list.",
                "reach": "Email on file. Not for the dialer.",
                "you": "No collector. Email does not need an agent.",
            }
        )
    branches.append(
        {
            "if": "Hours cut, or another hardship",
            "title": "Stay on the offer. Do not ask for the full payment first."
            if offer_bits
            else "Record the hardship. Do not ask for the full payment first.",
            "do": _do_line(offer_bits, "offer" if offer_bits else "contact"),
            "reach": _call_reach(attempts, cap, hour, "local"),
            "you": "Stay on the file." if agent else "Transfer only if you cannot offer the programme.",
        }
    )
    branches.append(
        {
            "if": "Consumer proposal, bankruptcy, or cease",
            "title": "Hold. Do not call. Leave the file.",
            "do": "Stop. No email, no SMS, no other number.",
            "reach": "",
            "you": "Insolvency queue. Nobody calls this file.",
        }
    )
    branches.append(
        {
            "if": "Customer asks for another channel",
            "title": "Finish this sentence, then switch the reach line.",
            "do": "Do not open a new promise.",
            "reach": "Email on file · after this sentence. Not for the dialer.",
            "you": "No collector. Email does not need an agent.",
        }
    )
    branches.append(
        {
            "if": "Wrong person, or a refused call",
            "title": "Do not argue. No further attempt today.",
            "do": "The next batch picks the next legal channel.",
            "reach": "",
            "you": "No collector for the rest of today.",
        }
    )
    return branches


def _email_branches() -> list[dict]:
    return [
        {
            "if": "Consumer proposal, bankruptcy, or cease",
            "title": "Hold. Do not call. Leave the file.",
            "do": "Stop. No email, no SMS, no other number.",
            "reach": "",
            "you": "Insolvency queue. Nobody calls this file.",
        }
    ]


def _do_line(offer_bits: dict | None, kind: str) -> str:
    if offer_bits:
        pct = _percent(offer_bits["payment_reduction_pct"])
        months = offer_bits["duration_months"]
        return (
            f"Offer {offer_bits['program_id']}, {pct} for {months} months, "
            "before asking for the full amount."
        )
    if kind == "contact":
        return "Make one collections call."
    return "Make one collections contact."


def _policy_line(offer_bits: dict | None) -> str:
    if offer_bits:
        return f"{HARDSHIP_POLICY} and {offer_bits['program_id']} version {offer_bits['version']}"
    return ATTEMPT_SOURCE


def _call_title(offer_bits, hour, agent) -> str:
    who = "This file is yours." if agent else "The file waits on a named queue."
    clock = f"{int(hour):02d}:00"
    if offer_bits:
        return f"Offer the 3-month plan, then call the primary phone at {clock}. {who}"
    return f"Call the primary phone at {clock}. {who}"


def _email_title(offer_bits) -> str:
    if offer_bits:
        return "Offer the 3-month plan, then send the reminder by email."
    return "Stop calling. Send the reminder by email."


def _call_reach(attempts, cap, hour, label: str) -> str:
    used = "unknown" if attempts is None else int(attempts) + 1
    return f"Primary phone · {int(hour):02d}:00 {label} · attempt {used} of {cap}. Not for the dialer."


def _email_reach(attempts, cap) -> str:
    used = "unknown" if attempts is None else attempts
    return f"Email on file · attempts {used} of {cap} · not a call. Not for the dialer."


def _you_line(agent: dict, needs_certification: bool, offer_bits) -> str:
    if needs_certification:
        return "A certified collector is on this shift. Stay on the file."
    if offer_bits:
        return "You are on this shift and can offer the plan. Stay on the file."
    return "You are on this shift. Stay on the file."


def _same_agent(agent) -> str:
    if agent is None:
        return "The queue, if the same shift is still open."
    return "Same agent if they are still on shift."


def _why(ctx: dict, include_money: bool) -> str:
    features = ctx.get("features") or {}
    parts = []
    dpd = features.get("max_current_dpd")
    if dpd is not None:
        parts.append(f"Open days past due {dpd}.")
    breaks = features.get("promise_break_count_prior")
    if breaks is not None:
        parts.append(f"Broken promises on or before the as-of date: {breaks}.")
    if include_money:
        if features.get("overdue_cad") is not None:
            parts.append(f"Past due {features['overdue_cad']} CAD.")
        if features.get("overdue_usd") is not None:
            parts.append(f"Past due {features['overdue_usd']} USD.")
        parts.append(
            f"{UNLINKED_CASES:,} cases and {UNLINKED_OVERDUE_CAD} CAD overdue stay out of the customer total."
        )
    case_id = features.get("worst_open_case_id")
    if case_id:
        parts.append(f"Case {case_id}.")
    return " ".join(parts) if parts else "The open case is the file in front of you."


def _rules(ctx: dict, attempts, cap: int) -> str:
    parts = [
        "No cease-contact. No insolvency or deceased hold.",
        f"{ATTEMPT_QUOTE}",
        f"Attempts already used this window: {attempts if attempts is not None else 'unknown'} of {cap}.",
        "Not for the dialer.",
    ]
    if ctx.get("national_dncl") is True:
        parts.append("National DNCL is telemarketing only and did not create a hold.")
    if ctx.get("time_zone_status") != "known":
        parts.append("The hour is a label. The local window is not certified.")
    return " ".join(parts)


def _shell(ctx: dict, action_kind: str) -> dict:
    return {
        "title": "",
        "do": "",
        "reach": "",
        "you": "",
        "branches": [],
        "why": "",
        "rules": "",
        "policy": "",
        "stored": {
            "release_id": ctx["release_id"],
            "business_as_of": ctx["as_of"],
            "feature_set_version": ctx["feature_set_version"],
            "identity_rule_version": ctx.get("identity_rule_version") or "",
            "policy_version": "",
            "test_cell": ctx.get("test_cell"),
            "action_kind": action_kind,
            "for_dialer": False,
            "golden_id": ctx.get("golden_id"),
            "execution_key": _execution_key(ctx, action_kind),
        },
    }


def _finish(card: dict) -> dict:
    validate_card(card)
    return card


def _stopped(ctx: dict) -> bool:
    features = ctx.get("features") or {}
    return any(features.get(name) is True for name in ("cease_contact", "deceased", "bankruptcy", "consumer_proposal"))


def _stop_name(ctx: dict) -> str:
    features = ctx.get("features") or {}
    names = [name for name in ("cease_contact", "deceased", "bankruptcy", "consumer_proposal") if features.get(name) is True]
    return ", ".join(names) if names else "hold"


def _unstaffed(reach: str) -> str:
    note = "09:00 is unstaffed. The hour stays 18:00."
    if note in reach:
        return reach
    return (reach + " " + note).strip()


def _asked_hour(value: str) -> int | None:
    import re

    match = re.search(r"(\d{1,2})", value or "")
    if match is None:
        return None
    return int(match.group(1))


def _percent(reduction) -> str:
    if reduction is None:
        return "the programme reduction"
    number = float(reduction)
    if number <= 1:
        return f"{int(round(number * 100))}%"
    return f"{number:g}%"


def _minutes(value) -> int | None:
    if value in (None, ""):
        return None
    text = str(value)
    hour, _, minute = text.partition(":")
    if not hour.isdigit():
        return None
    return int(hour) * 60 + (int(minute) if minute.isdigit() else 0)


def _language_code(value: str | None) -> str | None:
    if not value:
        return None
    text = value.strip().lower()
    if text.startswith("fr") or "french" in text:
        return "FR"
    if text.startswith("en") or "english" in text:
        return "EN"
    return text.upper()


def _execution_key(ctx: dict, action_kind: str) -> str:
    features = ctx.get("features") or {}
    return "|".join(
        [
            str(ctx.get("golden_id") or ""),
            str(features.get("worst_open_case_id") or ""),
            str(ctx.get("release_id") or ""),
            str(ctx.get("feature_set_version") or ""),
            action_kind,
        ]
    )
