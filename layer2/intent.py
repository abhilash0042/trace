"""Score a question into a certified route and optional filters.

Several wordings can point at the same metric. The highest score wins. A tie is
reported instead of guessing. A supplied metric_id still selects the formula.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Phrases that mean the same route. Longer phrases are listed so a specific
# reading can outscore a vague one.
_SIGNALS: dict[str, tuple[str, ...]] = {
    "broken_prior": (
        "previously broken",
        "prior broken",
        "already broken",
        "earlier broken",
        "broken before",
        "already broke",
        "broke more",
        "break the next",
    ),
    "broken_site": ("broken promise", "broken-promise", "promise break", "promise-break"),
    "avg_dpd": ("days past due", "how overdue", "average dpd"),
    "rpc": ("right-party", "right party", "reached the customer", "local hour"),
    "delinquency": ("day late", "days late", "delinquency", "past due"),
    "roll": (
        "roll rate",
        "rolled",
        "roll forward",
        "worsened",
        "worse bucket",
        "were worse",
        "got worse",
        "deteriorated",
        "slipped further",
    ),
    "kept_cell": ("champion", "challenger"),
    "kept_august": ("promise kept", "promise-kept", "kept rate"),
    "hardship": ("hardship rate",),
    "paid": ("paid against", "dollars collected", "amount collected"),
    "ptp": ("ptp rate", "ptp per rpc", "promise rate", "promises taken", "promises per right"),
    "cost_rpc": ("cost per rpc", "cost per right-party", "cost per right party"),
    "payroll": ("payroll", "missed pay", "late payroll"),
    "cure_pilot": ("vulnerable",),
    "cure_july": ("cured", "back to current", "cure rate"),
    "writeoff": ("charged off", "charge-off", "charge off", "written off", "write-off"),
    "attempts": ("attempts per", "touches per"),
    "cost": ("cost", "spend", "expense", "expensive"),
    "disputes": ("late-fee", "late fee", "dispute"),
    "hours": ("permitted", "local window", "after hours", "out of hours", "calling hours"),
    "open_bucket": ("open today", "by bucket", "each bucket", "per bucket"),
    "dialer": ("dialer", "outage"),
}

_METRIC_ROUTE = {
    "average_dpd": "avg_dpd",
    "rpc_rate": "rpc",
    "delinquency_rate": "delinquency",
    "roll_rate": "roll",
    "hardship_rate": "hardship",
    "collected_amount": "paid",
    "write_off_rate": "writeoff",
    "contact_attempts_per_case": "attempts",
    "cost_per_contact": "cost",
    "ptp_rate": "ptp",
    "cost_per_rpc": "cost_rpc",
    "payroll_delay_share": "payroll",
}

_CHANNELS = {
    "call": ("phone", "dial", "call"),
    "sms": ("sms", "text message"),
    "email": ("e-mail", "email"),
    "letter": ("letter",),
    "push": ("push",),
    "chat": ("chat",),
    "ivr": ("ivr",),
}


@dataclass
class Reading:
    route: str
    channel: str | None = None
    outbound_only: bool = False
    ambiguous: tuple[str, ...] = ()
    group: str | None = None


def read_question(text: str, metric_id: str = "") -> Reading:
    low = " ".join(text.lower().split())
    metric = (metric_id or "").strip()
    channel = _named_channel(low)
    outbound_only = "outbound" in low
    group = named_group(low)

    if metric == "broken_promise_rate":
        route = "broken_prior" if _score(low, "broken_prior") else "broken_site"
        return Reading(route, channel, outbound_only, group=group)
    if metric == "promise_kept_rate":
        route = "kept_cell" if _score(low, "kept_cell") else "kept_august"
        return Reading(route, channel, outbound_only, group=group)
    if metric == "cure_rate":
        route = "cure_pilot" if "vulnerable" in low or "pilot" in low else "cure_july"
        return Reading(route, channel, outbound_only, group=group)
    if metric in _METRIC_ROUTE:
        return Reading(_METRIC_ROUTE[metric], channel, outbound_only, group=group)

    if _dialer(low):
        return Reading("dialer", channel, outbound_only, group=group)
    if _person_list(low):
        return Reading("person_list", channel, outbound_only, group=group)
    if _people_count(low):
        return Reading("", channel, outbound_only, group=group)

    scored = [(route, _score(low, route)) for route in _SIGNALS]
    scored = [(route, score) for route, score in scored if score > 0]
    scored = _specific_wins(scored, low)
    if not scored:
        return Reading("", channel, outbound_only, group=group)
    scored.sort(key=lambda item: (-item[1], item[0]))
    best = scored[0][1]
    leaders = [route for route, score in scored if score == best]
    if len(leaders) > 1:
        return Reading("", channel, outbound_only, tuple(leaders), group)
    return Reading(leaders[0], channel, outbound_only, group=group)


def _score(low: str, route: str) -> int:
    score = sum(1 for phrase in _SIGNALS[route] if phrase in low)
    if route == "kept_august" and "august" in low and "kept" in low:
        score += 2
    if route == "avg_dpd" and "queue" in low and any(
        word in low for word in ("days past due", "dpd", "overdue", "arrears", "how overdue")
    ):
        score += 2
    if route == "delinquency" and "card" not in low:
        return 0
    if route == "cost" and not any(word in low for word in ("cost", "spend", "expense", "expensive")):
        return 0
    if route == "cure_july" and "july" not in low and "cure" not in low:
        return 0
    if route == "ptp" and any(word in low for word in ("broken", "kept")):
        return 0
    if route == "open_bucket" and "bucket" not in low:
        return 0
    if route == "hours" and "outside" in low and "hour" in low:
        score += 2
    if route == "disputes" and "dispute" in low:
        score += 1
    return score


def _specific_wins(scored: list[tuple[str, int]], low: str) -> list[tuple[str, int]]:
    """A narrower reading beats the general one when both match."""
    have = {route: score for route, score in scored}
    if have.get("broken_prior") and have.get("broken_site"):
        have.pop("broken_site")
    if have.get("kept_cell") and have.get("kept_august"):
        have.pop("kept_august")
    if have.get("cure_pilot") and have.get("cure_july"):
        have.pop("cure_july")
    if have.get("delinquency") and have.get("avg_dpd"):
        if any(word in low for word in ("share", "portion", "percent")):
            have.pop("avg_dpd")
        else:
            have.pop("delinquency")
    if have.get("cost_rpc"):
        have.pop("cost", None)
        have.pop("rpc", None)
    if have.get("ptp"):
        have.pop("rpc", None)
        have.pop("kept_august", None)
    if have.get("payroll"):
        have.pop("paid", None)
    return list(have.items())


def named_group(low: str) -> str | None:
    """Allowlisted grouping. The first matching phrase wins."""
    rules = (
        ("prior", ("previously broken", "prior broken", "already broken", "already broke", "break the next")),
        ("hour", ("by hour", "by local hour", "each hour", "local hour")),
        ("queue", ("by queue", "each queue", "per queue")),
        ("province", ("by province", "each province", "per province")),
        ("site", ("by site", "by office", "agent site", "each office", "which office")),
        ("channel", ("by channel", "per channel", "each channel", "split by channel")),
        ("bucket", ("by bucket", "by current bucket", "each bucket", "per bucket")),
        ("cell", ("test cell", "champion", "challenger")),
        ("product", ("by product", "each product", "per product", "by primary product")),
    )
    found = [name for name, phrases in rules if any(phrase in low for phrase in phrases)]
    if not found:
        return None
    if len(found) == 1:
        return found[0]
    return found[0]


def _named_channel(low: str) -> str | None:
    """A channel the question names. 'by channel' is a grouping, not a channel."""
    stripped = low.replace("by channel", " ").replace("per channel", " ").replace("each channel", " ")
    found = [
        channel
        for channel, words in _CHANNELS.items()
        if any(word in stripped for word in words)
    ]
    if len(found) == 1:
        return found[0]
    return None


def _people_count(low: str) -> bool:
    """A headcount or list of people stays on gold instead of a rate metric."""
    if re.search(r"\b(rate|average|avg|share|percent|percentage|how often)\b", low):
        return False
    if not re.search(r"\b(customers?|people|persons?)\b", low):
        return False
    return re.search(r"\b(how many|number of|which|who|list)\b", low) is not None


def _person_list(low: str) -> bool:
    """A list of people, not a rate. Needs a province, a day threshold, and a broken promise."""
    if not re.search(r"\b(customers?|people|persons?|who)\b", low):
        return False
    if re.search(r"\b(rate|average|avg|share|percent|percentage|how often)\b", low):
        return False
    broken = re.search(
        r"\b(broken promises?|broke a promise|broken arrangements?|broke an arrangement)\b",
        low,
    )
    if broken is None:
        return False
    from layer2.gold import min_dpd, province_code

    return province_code(low) is not None and min_dpd(low) is not None


def _dialer(low: str) -> bool:
    if "dialer" in low or "outage" in low:
        return True
    return "23" in low and "24" in low and "call" in low
