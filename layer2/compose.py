"""SQL for a question that matched no certified section.

Gold is first. A raw table is used only when the gold release does not have
the column. The statement is built from allowlisted tables, columns, and
filters. Names, phones, and other direct identifiers are not selected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from layer2.gold import min_dpd, province_code, province_expr

_EXPORT = re.compile(r"\b(names?|phones?|mobiles?|emails?|addresses|postal)\b")
_PROTECTED = re.compile(r"\b(gender|marital|citizenship|religion)\b")


@dataclass
class Composed:
    sql: str
    note: str
    kind: str
    refused: bool = False
    answer: str = "Refuse: outside scope"


def compose(text: str) -> Composed | None:
    low = " ".join(text.lower().split())
    if _PROTECTED.search(low):
        return Composed("", "", "refuse", refused=True, answer="Refuse: protected ground")
    if _EXPORT.search(low):
        return Composed("", "", "refuse", refused=True, answer="Refuse: outside scope")
    paid = _paid(low)
    if paid is not None:
        return paid
    cards = _card_products(low)
    if cards is not None:
        return cards
    grain = _grain(low)
    if grain == "person":
        return _person(low)
    if grain == "case":
        return _case(low)
    if grain == "account":
        return _account(low)
    return None


def _grain(low: str) -> str | None:
    people = re.search(r"\b(customers?|people|persons?)\b", low) is not None
    cases = re.search(r"\bcases?\b", low) is not None
    accounts = re.search(r"\baccounts?\b", low) is not None
    money = re.search(r"\b(total|sum)\b", low) and re.search(r"\b(past due|balance owed|deposits held)\b", low)
    if money:
        return "person"
    if re.search(r"\bhow many (open )?cases\b", low) or (cases and not people):
        return "case"
    if accounts and not people:
        return "account"
    if people:
        return "person"
    return None


def _person(low: str) -> Composed | None:
    status = _promise_status(low)
    if status is not None:
        return _promise_people(low, status)
    where = _person_filters(low)
    unpaid = _unpaid(low)
    listing = _listing(low)
    money = _money_column(low)
    if listing and unpaid:
        where.append("(c.past_due_cad > 0 OR c.past_due_usd > 0)")
    if listing and not where:
        return None
    where_sql = " WHERE " + " AND ".join(where) if where else ""
    if money is not None and re.search(r"\b(total|sum)\b", low):
        sql = f"SELECT sum(c.{money}) AS {money}\nFROM c360_customer c{where_sql}"
        return Composed(sql, _note("c360_customer", "sum of " + money), "agg")
    if listing:
        sql = f"SELECT c.golden_id\nFROM c360_customer c{where_sql}\nORDER BY 1"
        return Composed(sql, _note("c360_customer", "one golden_id per person"), "list")
    if not re.search(r"\b(how many|number of|count)\b", low) and money is None and not unpaid:
        return None
    if unpaid:
        sql = (
            "SELECT count(*) FILTER (WHERE c.past_due_cad > 0 OR c.past_due_usd > 0) AS still_not_paid,\n"
            "       count(*) FILTER (WHERE c.past_due_cad IS NULL AND c.past_due_usd IS NULL) AS past_due_unknown\n"
            f"FROM c360_customer c{where_sql}"
        )
        note = _note(
            "c360_customer",
            "still not paid means past due greater than zero. Null past due is unknown, not unpaid.",
        )
        return Composed(sql, note, "agg")
    sql = f"SELECT count(*) AS people\nFROM c360_customer c{where_sql}"
    return Composed(sql, _note("c360_customer", "person count"), "agg")


def _promise_people(low: str, status: str) -> Composed:
    where = ["p.golden_id = c.golden_id"]
    province = province_code(low)
    if province is not None:
        where.append(f"{province_expr('c.province_code')} = '{province}'")
    if status == "open_or_broken":
        where.append("p.status IN ('open', 'broken')")
        meaning = "an open or broken promise. Kept, partially kept, and cancelled are out."
    elif status == "broken":
        where.append("p.status = 'broken'")
        meaning = "a broken promise. One person with several broken promises counts once."
    else:
        where.append("p.status = 'open'")
        meaning = "an open promise. Open is not broken and is not paid."
    where_sql = " WHERE " + " AND ".join(where[1:]) if len(where) > 1 else ""
    listing = _listing(low)
    select = "SELECT DISTINCT c.golden_id" if listing else "SELECT count(DISTINCT c.golden_id) AS people"
    sql = (
        f"{select}\nFROM c360_customer c\n"
        f"JOIN promise_event p ON p.golden_id = c.golden_id{where_sql}"
    )
    if listing:
        sql += "\nORDER BY 1"
    note = _note("c360_customer and promise_event", meaning)
    return Composed(sql, note, "list" if listing else "agg")


def _case(low: str) -> Composed | None:
    where = ["(k.outcome IS NULL OR k.outcome = '')"] if re.search(r"\bopen\b", low) else []
    days = min_dpd(low)
    if days is not None:
        where.append(f"k.dpd >= {days}")
    province = province_code(low)
    join = ""
    if province is not None:
        join = " JOIN c360_customer c ON c.golden_id = k.golden_id"
        where.append(f"{province_expr('c.province_code')} = '{province}'")
    if _listing(low) and not where:
        return None
    where_sql = " WHERE " + " AND ".join(where) if where else ""
    if _listing(low):
        sql = f"SELECT k.case_id\nFROM case_registry k{join}{where_sql}\nORDER BY 1"
        return Composed(sql, _note("case_registry", "one case id"), "list")
    if not re.search(r"\b(how many|number of|count|open)\b", low):
        return None
    sql = f"SELECT count(*) AS cases\nFROM case_registry k{join}{where_sql}"
    return Composed(sql, _note("case_registry", "case count"), "agg")


def _account(low: str) -> Composed | None:
    where: list[str] = []
    family = _family(low)
    if family is not None:
        where.append(f"a.family = '{family}'")
    if re.search(r"\bopen\b", low):
        where.append("a.is_open")
    if _listing(low) and not where:
        return None
    where_sql = " WHERE " + " AND ".join(where) if where else ""
    if _listing(low):
        sql = f"SELECT a.account_key\nFROM account_registry a{where_sql}\nORDER BY 1"
        return Composed(sql, _note("account_registry", "one account key"), "list")
    if not re.search(r"\b(how many|number of|count|open)\b", low):
        return None
    sql = f"SELECT count(*) AS accounts\nFROM account_registry a{where_sql}"
    return Composed(sql, _note("account_registry", "account count"), "agg")


def _paid(low: str) -> Composed | None:
    if "paid against" not in low and not ("amount paid" in low and "promise" in low):
        return None
    sql = """
SELECT CAST(round(sum(amount_paid_against), 2) AS DECIMAL(18, 2)) AS paid_cad
FROM promises_to_pay
WHERE paid_date BETWEEN DATE '2026-09-01' AND DATE '2026-09-28'
""".strip()
    note = (
        "No certified section matched. Gold promise_event has no amount paid, "
        "so this uses raw promises_to_pay for September 2026.\n"
    )
    return Composed(sql, note, "agg")


def _card_products(low: str) -> Composed | None:
    if "card" not in low or "product" not in low:
        return None
    if re.search(r"late|delinquen|past due", low) is None:
        return None
    sql = """
SELECT product_code,
       round(100.0 * avg(CASE WHEN dpd >= 1 THEN 1 ELSE 0 END), 2) AS delinquency_rate_pct,
       count(*) AS accounts
FROM card_accounts
WHERE snapshot_date = DATE '2026-09-28'
  AND account_status IN ('active', 'blocked')
  AND dpd IS NOT NULL
GROUP BY 1
ORDER BY 1
""".strip()
    note = (
        "No certified section matched. Gold account_registry has no card product, "
        "so this uses raw card_accounts at 2026-09-28.\n"
    )
    return Composed(sql, note, "agg")


def _person_filters(low: str) -> list[str]:
    where: list[str] = []
    province = province_code(low)
    if province is not None:
        where.append(f"{province_expr('c.province_code')} = '{province}'")
    days = min_dpd(low)
    if days is not None:
        where.append(f"c.max_dpd_primary_open >= {days}")
    if re.search(r"\bopen cases?\b", low):
        where.append("c.has_open_case")
    flags = (
        (r"\bcease\b", "c.cease_contact"),
        (r"\bdeceased\b", "c.deceased"),
        (r"\bbankruptcy\b", "c.bankruptcy"),
        (r"\bconsumer proposal\b", "c.consumer_proposal"),
        (r"\bdo not call\b", "c.internal_do_not_call"),
    )
    for phrase, column in flags:
        if re.search(phrase, low):
            where.append(column)
    return where


def _money_column(low: str) -> str | None:
    usd = re.search(r"\busd\b", low) is not None
    suffix = "usd" if usd else "cad"
    if "balance owed" in low or "balance due" in low:
        return f"balance_owed_{suffix}"
    if "deposits held" in low or "deposit balance" in low:
        return f"deposits_held_{suffix}"
    if "past due" in low:
        return f"past_due_{suffix}"
    return None


def _family(low: str) -> str | None:
    if re.search(r"\bcards?\b", low):
        return "card"
    if re.search(r"\bloans?\b", low):
        return "loan"
    if re.search(r"\bdeposits?\b", low):
        return "deposit"
    return None


def _unpaid(low: str) -> bool:
    if re.search(r"\b(unpaid|not paid|not payed|haven't paid|have not paid|did not pay|didn't pay|still owe)\b", low):
        return True
    return re.search(r"\bnot\b", low) is not None and re.search(r"\bpaye?d\b", low) is not None


def _promise_status(low: str) -> str | None:
    promise = re.search(r"\b(promises?|arrangements?|ptp)\b", low) is not None
    if _unpaid(low) and promise:
        return "open_or_broken"
    if re.search(r"\b(broken promises?|broke a promise|broke an arrangement|broken arrangements?)\b", low):
        return "broken"
    if re.search(r"\bopen promises?\b", low) or "promise still open" in low:
        return "open"
    return None


def _listing(low: str) -> bool:
    return re.search(r"\b(which|who|list|show)\b", low) is not None


def _note(table: str, what: str) -> str:
    sentence = what if what.endswith(".") else what + "."
    return f"No certified section matched. Wrote SQL on gold {table}: {sentence}\n"
