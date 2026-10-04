"""Read a time window out of a question.

The exam day is 2026-09-28. A month that contains that day ends on that day,
not on the calendar month-end. "Last month" is August 2026. A missing window
means the certified window already baked into that metric.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta

AS_OF = date(2026, 9, 28)

_MONTHS = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}


@dataclass(frozen=True)
class Span:
    start: str
    end: str
    start_exclusive: bool = False
    end_open: bool = False

    def label(self) -> str:
        if self.end_open:
            return f"from {self.start}"
        if self.start_exclusive:
            return f"after {self.start} through {self.end}"
        return f"{self.start} through {self.end}"


SEP = Span("2026-09-01", "2026-09-28")
AUG = Span("2026-08-01", "2026-08-31")
JUL = Span("2026-07-01", "2026-07-31")
Q3 = Span("2026-07-01", "2026-09-28")
YTD = Span("2026-01-01", "2026-09-28", end_open=True)
TRAIL = Span("2025-09-28", "2026-09-28", start_exclusive=True)
AS_OF_DAY = Span("2026-09-28", "2026-09-28")
ROLL = ("2026-03-31", "2026-06-30")

# Which certified window a route already uses. "none" ignores dates.
EXAM = {
    "rpc": "sep",
    "cost": "sep",
    "paid": "sep",
    "hours": "sep",
    "ptp": "sep",
    "cost_rpc": "sep",
    "kept_august": "aug",
    "cure_july": "jul",
    "broken_site": "q3",
    "hardship": "ytd",
    "writeoff": "trail",
    "roll": "roll",
    "delinquency": "snap",
    "payroll": "snap",
}

DEFAULT_GROUP = {
    "roll": "product",
    "rpc": "hour",
    "cost": "channel",
    "delinquency": "product",
    "avg_dpd": "queue",
    "broken_prior": "prior",
    "broken_site": "site",
    "kept_august": None,
    "kept_cell": "cell",
    "cure_july": None,
    "cure_pilot": "certified",
    "writeoff": "product",
    "attempts": "bucket",
    "hardship": "product",
    "paid": None,
    "disputes": None,
    "hours": "province",
    "open_bucket": "bucket",
    "dialer": None,
    "ptp": None,
    "cost_rpc": "channel",
    "payroll": None,
}

_SPAN = {
    "sep": SEP,
    "aug": AUG,
    "jul": JUL,
    "q3": Q3,
    "ytd": YTD,
    "trail": TRAIL,
    "snap": AS_OF_DAY,
}


def is_exam(route: str, span: Span | None, roll: tuple[str, str] | None) -> bool:
    kind = EXAM.get(route, "none")
    if kind == "none":
        return roll is None and span in (None, AS_OF_DAY)
    if kind == "roll":
        return roll is None or roll == ROLL
    expected = _SPAN[kind]
    return span is None or span == expected


def exam_span(route: str) -> Span | None:
    kind = EXAM.get(route, "none")
    if kind in ("none", "roll"):
        return None
    return _SPAN[kind]


def parse_period(text: str) -> Span | None:
    low = " ".join(text.lower().split())
    if re.search(r"\b(12 months|twelve months|past year|last year|last 12)\b", low):
        return TRAIL
    if "third quarter" in low or re.search(r"\bq3\b", low):
        return Q3
    if "last month" in low:
        return AUG
    if "this month" in low:
        return SEP
    if re.search(r"\btoday\b", low):
        return AS_OF_DAY
    iso = re.findall(r"\b(20\d{2}-\d{2}-\d{2})\b", low)
    if len(iso) >= 2:
        return Span(iso[0], iso[1])
    if len(iso) == 1:
        day = iso[0]
        return Span(day, day)
    found = _month_hits(low)
    if len(found) >= 2:
        start = _month_bounds(found[0][0], found[0][1], low)[0]
        end = _month_bounds(found[1][0], found[1][1], low)[1]
        return Span(start.isoformat(), end.isoformat())
    if len(found) == 1:
        start, end = _month_bounds(found[0][0], found[0][1], low)
        return Span(start.isoformat(), end.isoformat())
    if re.search(r"\b(in 2026|this year|during 2026|opened in 2026)\b", low):
        return YTD
    return None


def parse_roll(text: str) -> tuple[str, str] | None:
    low = " ".join(text.lower().split())
    found = _month_hits(low)
    if len(found) >= 2:
        start = _month_end(found[0][0], found[0][1])
        end = _month_end(found[1][0], found[1][1])
        return start.isoformat(), end.isoformat()
    if len(found) == 1:
        end = _month_end(found[0][0], found[0][1])
        start_month = found[0][1] - 3
        start_year = found[0][0]
        if start_month <= 0:
            start_month += 12
            start_year -= 1
        start = _month_end(start_year, start_month)
        return start.isoformat(), end.isoformat()
    return None


def contact_bounds(span: Span) -> tuple[str, str]:
    """Inclusive start and exclusive end for a contact timestamp.

    September 2026 stops before the exam morning, matching the call-rate SQL.
    Any other window includes the whole end date.
    """
    if span.end == AS_OF.isoformat() and not span.end_open and not span.start_exclusive:
        return span.start, span.end
    year, month, day = (int(part) for part in span.end.split("-"))
    nxt = date(year, month, day) + timedelta(days=1)
    return span.start, nxt.isoformat()


def date_predicate(column: str, span: Span) -> str:
    if span.end_open:
        return f"{column} >= DATE '{span.start}'"
    if span.start_exclusive:
        return f"{column} > DATE '{span.start}' AND {column} <= DATE '{span.end}'"
    return f"{column} BETWEEN DATE '{span.start}' AND DATE '{span.end}'"


def _month_hits(low: str) -> list[tuple[int, int, int]]:
    hits = []
    for name, month in _MONTHS.items():
        if name == "may" and not re.search(r"\bmay\s+(20\d{2}|\d{1,2})\b|\b\d{1,2}\s+may\b", low):
            continue
        for match in re.finditer(rf"\b{name}\b", low):
            year = _year_near(low, match.start())
            hits.append((year, month, match.start()))
    hits.sort(key=lambda item: item[2])
    # "september" also matches "sep" if both are registered. Keep the longer hit.
    kept: list[tuple[int, int, int]] = []
    for hit in hits:
        if kept and hit[2] == kept[-1][2]:
            continue
        if kept and hit[1] == kept[-1][1] and abs(hit[2] - kept[-1][2]) < 4:
            continue
        kept.append(hit)
    return kept


def _year_near(low: str, index: int) -> int:
    window = low[max(0, index - 8) : index + 16]
    found = re.search(r"\b(20\d{2})\b", window)
    if found:
        return int(found.group(1))
    return AS_OF.year


def _month_bounds(year: int, month: int, low: str) -> tuple[date, date]:
    last = calendar.monthrange(year, month)[1]
    start = date(year, month, 1)
    end = date(year, month, last)
    names = [name for name, value in _MONTHS.items() if value == month and name != "may"]
    for name in names:
        day = re.search(rf"\b(\d{{1,2}})\s+{name}\b", low) or re.search(rf"\b{name}\s+(\d{{1,2}})\b", low)
        if day:
            chosen = min(int(day.group(1)), last)
            end = date(year, month, chosen)
            break
    if start <= AS_OF <= date(year, month, last):
        end = min(end, AS_OF)
    return start, end


def _month_end(year: int, month: int) -> date:
    last = calendar.monthrange(year, month)[1]
    return date(year, month, last)
