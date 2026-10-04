"""Hardship versions. The fields win over the description."""

from __future__ import annotations

import json
from datetime import date

LEVELS = {"none": 0, "possible": 1, "clear": 2}
AS_OF = date(2026, 9, 28)


def parse_products(raw) -> list[str]:
    if isinstance(raw, list):
        return [str(item) for item in raw]
    if raw in (None, ""):
        return []
    loaded = json.loads(raw)
    return [str(item) for item in loaded]


def terms(program: dict) -> dict:
    return {
        "program_id": program["program_id"],
        "version": str(program["version"]),
        "payment_reduction_pct": _num(program.get("payment_reduction_pct")),
        "duration_months": _num(program.get("duration_months")),
        "approver_level": program.get("approver_level"),
        "description": program.get("description"),
    }


def current_version(programs: list[dict], program_id: str, as_of: date = AS_OF) -> dict | None:
    """The covering version with the latest start. List order does not choose it."""
    chosen = None
    chosen_start = date.min
    for program in programs:
        if program["program_id"] != program_id:
            continue
        if not _covers(program, as_of):
            continue
        start = _date(program.get("effective_from")) or date.min
        if chosen is None or start >= chosen_start:
            chosen = program
            chosen_start = start
    return chosen


def evaluate(program: dict, facts: dict, as_of: date = AS_OF) -> tuple[str, str]:
    """Return (status, reason). status is eligible, needs_specialist_approval, or ineligible."""
    if not _covers(program, as_of):
        return "ineligible", "outside the version interval"
    products = parse_products(program.get("product_types"))
    if facts.get("product_type") not in products:
        return "ineligible", "product"
    dpd = facts.get("dpd")
    if dpd is None:
        return "ineligible", "insufficient_evidence"
    max_dpd = program.get("max_dpd")
    if max_dpd is not None and dpd > max_dpd:
        return "ineligible", "dpd"
    months = facts.get("months_on_book")
    minimum = program.get("min_months_on_book")
    if minimum not in (None, 0) and months is None:
        return "ineligible", "insufficient_evidence"
    if months is not None and minimum not in (None,) and months < minimum:
        return "ineligible", "months_on_book"
    uses = facts.get("uses_12m")
    cap = program.get("max_uses_12m")
    if cap is not None and uses is None:
        return "ineligible", "insufficient_evidence"
    if uses is not None and cap is not None and uses >= cap:
        return "ineligible", "uses"
    if program.get("excludes_insolvency") and facts.get("insolvency"):
        return "ineligible", "insolvency"
    if program.get("excludes_broken_plan_90d") and facts.get("broken_plan_90d"):
        return "ineligible", "broken_plan_90d"
    late_payroll = facts.get("late_payroll") is True and program.get("program_id") == "HP-LOAN-RED3"
    if program.get("requires_income_evidence") and facts.get("income_evidence") != "known" and not late_payroll:
        return "ineligible", "insufficient_evidence"
    level = facts.get("hardship_level")
    if level is None and late_payroll:
        level = "possible"
    if level is None:
        return "ineligible", "insufficient_evidence"
    if LEVELS.get(str(level), -1) < LEVELS.get(str(program.get("min_hardship_level")), 99):
        return "ineligible", "hardship_level"
    if program.get("approver_level") not in (None, "agent"):
        return "needs_specialist_approval", program["approver_level"]
    return "eligible", "fields"


def best_offer(programs: list[dict], facts: dict, as_of: date = AS_OF) -> dict | None:
    """One automatic offer. Specialist programmes are not offered as the collector's line."""
    eligible = []
    for program in programs:
        status, _reason = evaluate(program, facts, as_of)
        if status == "eligible":
            eligible.append(program)
    red3 = current_version(eligible, "HP-LOAN-RED3", as_of)
    if red3 is not None:
        return red3
    return eligible[0] if eligible else None


def _covers(program: dict, as_of: date) -> bool:
    start = _date(program.get("effective_from"))
    end = _date(program.get("effective_to"))
    if start is None or end is None:
        return False
    return start <= as_of <= end


def _date(value):
    if value is None:
        return None
    if isinstance(value, date):
        return value
    text = str(value)[:10]
    year, month, day = text.split("-")
    return date(int(year), int(month), int(day))


def _num(value):
    if value is None:
        return None
    if isinstance(value, int):
        return value
    number = float(value)
    if number.is_integer():
        return int(number)
    return number
