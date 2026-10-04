"""Person reads and the workbench list on the published Layer 1 release.

Money stays on c360_customer. A broken-promise list joins the case registry
and the repaired promise, then returns one golden_id.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import duckdb

from layer2.connect import connection_pin

UNLINKED_OPEN_OVERDUE_CAD = "6404.69"


@dataclass
class GoldPerson:
    golden_id: str
    row: dict
    identity_status: str
    contact_scheduling_enabled: bool
    historical_features_enabled: bool
    coverage: list[str]


def gold_person(con: duckdb.DuckDBPyConnection, golden_id: str) -> GoldPerson | None:
    cursor = con.execute(
        "SELECT * FROM gold.c360_customer WHERE golden_id = ?",
        [golden_id],
    )
    columns = [item[0] for item in cursor.description]
    found = cursor.fetchone()
    if found is None:
        return None
    row = dict(zip(columns, found))
    pin = connection_pin(con)
    capabilities = pin.manifest.get("capabilities") or {}
    scheduling = capabilities.get("contact_scheduling_enabled") is True
    history = capabilities.get("historical_features_enabled") is True
    identity = row["identity_status"]
    coverage = [
        f"Unlinked cases: {pin.unlinked_cases:,}, overdue {UNLINKED_OPEN_OVERDUE_CAD} CAD left out of the customer total.",
        f"Open book on gold is {pin.gold_open_book:,}, not 96,000.",
        f"identity_status is {identity}.",
        "contact_scheduling_enabled is false."
        if not scheduling
        else "contact_scheduling_enabled is true.",
        "historical_features_enabled is false. Gold history is not certified."
        if not history
        else "historical_features_enabled is true.",
    ]
    if identity == "review_pending":
        coverage.append("This person is review_pending. The identity is not clean.")
    return GoldPerson(
        golden_id=row["golden_id"],
        row=row,
        identity_status=identity,
        contact_scheduling_enabled=scheduling,
        historical_features_enabled=history,
        coverage=coverage,
    )


def province_expr(column: str) -> str:
    """Layer 1 left some province aliases unnormalized."""
    return f"""CASE {column}
      WHEN 'Ont.' THEN 'ON'
      WHEN 'B.C.' THEN 'BC'
      WHEN 'Alta.' THEN 'AB'
      WHEN 'Quebec' THEN 'QC'
      WHEN 'PQ' THEN 'QC'
      WHEN 'Man.' THEN 'MB'
      WHEN 'N.S.' THEN 'NS'
      ELSE {column}
    END"""


_QUEBEC_BROKEN = f"""
SELECT c.golden_id
FROM c360_customer c
JOIN case_registry k ON k.golden_id = c.golden_id
JOIN promise_event p ON p.case_id = k.case_id AND p.golden_id = c.golden_id
WHERE {province_expr("c.province_code")} = 'QC'
  AND k.dpd >= 60
  AND p.status = 'broken'
  AND (k.outcome IS NULL OR k.outcome = '')
GROUP BY 1
ORDER BY 1
"""


def quebec_broken_promises(con: duckdb.DuckDBPyConnection) -> list[str]:
    """One golden_id per Quebec person with an open case at 60+ DPD and a broken promise."""
    rows = con.execute(_QUEBEC_BROKEN).fetchall()
    return [row[0] for row in rows]


_PROVINCES = (
    ("british columbia", "BC"),
    ("nova scotia", "NS"),
    ("prince edward island", "PE"),
    ("newfoundland", "NL"),
    ("new brunswick", "NB"),
    ("saskatchewan", "SK"),
    ("northwest territories", "NT"),
    ("quebec", "QC"),
    ("québec", "QC"),
    ("ontario", "ON"),
    ("alberta", "AB"),
    ("manitoba", "MB"),
    ("yukon", "YT"),
    ("nunavut", "NU"),
    ("b.c.", "BC"),
    ("alta.", "AB"),
    ("ont.", "ON"),
    ("man.", "MB"),
    ("n.s.", "NS"),
    ("pq", "QC"),
    ("qc", "QC"),
    ("bc", "BC"),
    ("ab", "AB"),
    ("mb", "MB"),
    ("sk", "SK"),
    ("ns", "NS"),
    ("nb", "NB"),
    ("nl", "NL"),
    ("pe", "PE"),
    ("nt", "NT"),
    ("yt", "YT"),
    ("nu", "NU"),
)


def province_code(text: str) -> str | None:
    """Canonical province from the question. Bare 'on' is not Ontario."""
    low = f" {text.lower()} "
    for name, code in _PROVINCES:
        if re_name(name, low):
            return code
    return None


def re_name(name: str, padded: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", padded) is not None


def min_dpd(text: str) -> int | None:
    low = text.lower()
    match = (
        re.search(r"at least\s+(\d+)", low)
        or re.search(r"(\d+)\s*(?:\+|or more|or higher|plus)", low)
        or re.search(r"(\d+)\s+days?\s+or more", low)
    )
    if match is None:
        return None
    return int(match.group(1))


def person_list_sql(province: str, least_dpd: int) -> str:
    """One golden_id. Money stays on the person row and is not joined here."""
    if province not in {code for _name, code in _PROVINCES}:
        raise ValueError(province)
    if least_dpd < 0 or least_dpd > 9999:
        raise ValueError(least_dpd)
    return f"""
SELECT c.golden_id
FROM c360_customer c
JOIN case_registry k ON k.golden_id = c.golden_id
JOIN promise_event p ON p.case_id = k.case_id AND p.golden_id = c.golden_id
WHERE {province_expr("c.province_code")} = '{province}'
  AND k.dpd >= {least_dpd}
  AND p.status = 'broken'
  AND (k.outcome IS NULL OR k.outcome = '')
GROUP BY 1
ORDER BY 1
"""
