"""Silver normalization. Originals stay beside cleaned values."""

from __future__ import annotations

import json
import re
from datetime import datetime

PROVINCE_ALIASES = {
    "ONT.": "ON",
    "B.C.": "BC",
    "ALTA.": "AB",
    "QUEBEC": "QC",
    "PQ": "QC",
    "MAN.": "MB",
    "N.S.": "NS",
}

_POSTAL = re.compile(r"^[A-Z]\d[A-Z]\d[A-Z]\d$")
_NANP10 = re.compile(r"^\d{10}$")


def null_class(value: str | None) -> str:
    """Separate blank, the real code NA, a mask, and a present value."""
    if value is None:
        return "blank"
    text = str(value)
    if text == "":
        return "blank"
    if text == "NA":
        return "categorical_na"
    if "x" in text.lower() and any(ch.isdigit() for ch in text):
        return "masked"
    return "present"


def map_province(raw: str | None) -> str | None:
    if raw is None or str(raw).strip() == "":
        return None
    text = str(raw).strip()
    mapped = PROVINCE_ALIASES.get(text.upper())
    if mapped:
        return mapped
    if re.fullmatch(r"[A-Za-z]{2}", text):
        return text.upper()
    return None


def postal_code(raw: str | None) -> tuple[str | None, str]:
    if raw is None or str(raw).strip() == "":
        return None, "blank"
    compact = re.sub(r"[^A-Za-z0-9]", "", str(raw)).upper()
    if _POSTAL.match(compact):
        return f"{compact[:3]} {compact[3:]}", "ok"
    return None, "invalid"


def phone10(raw: str | None) -> str | None:
    """Full NANP number only. Masks and extensions do not become a phone."""
    if raw is None:
        return None
    if "x" in str(raw).lower():
        return None
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if _NANP10.match(digits):
        return digits
    return None


def phone_mask62(raw: str | None) -> str | None:
    if raw is None or "x" not in str(raw).lower():
        return None
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) >= 8:
        return digits[:6] + digits[-2:]
    return None


def channel_clean(channel: str | None, channel_v2: str | None, on_or_after_cutover: bool) -> tuple[str | None, str]:
    """Prefer channel_v2 on/after REL-0926. Blank strings are null."""
    old = None if channel is None or str(channel).strip() == "" else str(channel).strip()
    new = None if channel_v2 is None or str(channel_v2).strip() == "" else str(channel_v2).strip()
    if on_or_after_cutover and new:
        return new, "channel_v2"
    if old:
        return old, "channel"
    if new:
        return new, "channel_v2_fallback"
    return None, "missing"


def parse_dob(raw: str | None) -> tuple[str | None, bool]:
    """Return an ISO date and whether the source text had two calendar readings.

    An ambiguous date is not used as a hard conflict.
    """
    if raw is None or str(raw).strip() == "":
        return None, False
    text = str(raw).strip()
    try:
        if re.fullmatch(r"\d{8}", text):
            return datetime.strptime(text, "%Y%m%d").date().isoformat(), False
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return datetime.strptime(text, "%Y-%m-%d").date().isoformat(), False
        if re.fullmatch(r"\d{4}/\d{2}/\d{2}", text):
            return datetime.strptime(text, "%Y/%m/%d").date().isoformat(), False
        match = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
        if not match:
            return None, False
        first, second, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
        if first > 12 and second <= 12:
            return datetime(year, second, first).date().isoformat(), False
        if second > 12 and first <= 12:
            return datetime(year, first, second).date().isoformat(), False
        return None, True
    except ValueError:
        return None, False


def parse_month_end(raw: str | None) -> str | None:
    """ISO, unambiguous day/month, unambiguous month/day, or YYYYMMDD."""
    if raw is None or str(raw).strip() == "":
        return None
    text = str(raw).strip()
    if re.fullmatch(r"\d{8}", text):
        return datetime.strptime(text, "%Y%m%d").date().isoformat()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if not match:
        return None
    a, b, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
    if a > 12 and b <= 12:
        return datetime(year, b, a).date().isoformat()
    if b > 12 and a <= 12:
        return datetime(year, a, b).date().isoformat()
    return None


def parse_account_ids(raw: str | None) -> list[str]:
    """JSON array, one bare id, or a semicolon list."""
    if raw is None or str(raw).strip() == "":
        return []
    text = str(raw).strip()
    if text.startswith("["):
        parsed = json.loads(text)
        if not isinstance(parsed, list):
            raise ValueError("account_ids JSON is not a list")
        return [str(item) for item in parsed]
    if ";" in text:
        return [part.strip() for part in text.split(";") if part.strip()]
    return [text]


def fold_name(raw: str | None) -> str:
    if raw is None:
        return ""
    text = str(raw).upper()
    text = text.replace("É", "E").replace("È", "E").replace("Ê", "E").replace("Ë", "E")
    text = text.replace("À", "A").replace("Â", "A").replace("Ô", "O").replace("Ù", "U")
    text = text.replace("Ç", "C").replace("Î", "I").replace("Ï", "I")
    text = re.sub(r"[^A-Z0-9 ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()
