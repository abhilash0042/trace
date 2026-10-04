"""Allowlisted spans. A free-text summary is not a feature."""

from __future__ import annotations

import hashlib
import re

EXTRACTOR_VERSION = "allowlist-v1"

PROTECTED = re.compile(
    r"gender|marital|married|\bpartner\b|citizenship|citizen|household|dependants?|dependents?|"
    r"newcomer|accessibility|accent|vulnerab|disabilit|illness",
    re.IGNORECASE,
)

_INCOME = re.compile(
    r"laid off|lost (?:my |the )?(?:job|overtime)|less pay|no income|pas de revenu|"
    r"off work|struggl|hard this month|things are hard|hours?.{0,24}(?:cut|reduc)|"
    r"shifts cut|pay was cut|position eliminated|days a week|"
    r"hardship option|mis à pied|mise a pied|difficile|serré ce mois|l'AE|"
    r"reduced hours|heures r[eé]duites|licenci|ch[oô]mage|"
    r"income (?:dropped|fell)|revenu",
    re.IGNORECASE,
)
_DISPUTE = re.compile(
    r"\bdispute\b|contestation|not my (?:charge|fee)|fee (?:was|is) wrong|"
    r"payment (?:did not|didn't|not) post|frais incorrect|"
    r"don't agree with that charge|do not agree with that charge|"
    r"charged a late fee|statement is wrong|amounts don't add up|paid on time",
    re.IGNORECASE,
)
_PREFERENCE = re.compile(
    r"call me|email me|text me|by email|par courriel|next week|payment plan|"
    r"can pay|pmt can be reduced|paiement peut|will try to pay|promised|"
    r"i can pay|online banking",
    re.IGNORECASE,
)
_CEASE = re.compile(
    r"stop calling|stop contacting|cease contact|do not contact me|"
    r"take me off|ne m'appelez plus|arr[eê]tez d'appeler|cessez de",
    re.IGNORECASE,
)
_CUSTOMER_NOTE = re.compile(
    r"\b(?:cust|customer|client|rpc|spoke|parl[eé]|appel[eé])\b",
    re.IGNORECASE,
)

CLAIM_PATTERNS = (
    ("income_disruption", _INCOME),
    ("dispute", _DISPUTE),
    ("resolution_preference", _PREFERENCE),
    ("cease_request", _CEASE),
)


def extract_spans(
    text: str,
    *,
    source_id: str,
    source_kind: str,
    speaker: str,
    file_hash: str | None = None,
    known_time: str = "known",
    language: str | None = None,
) -> list[dict]:
    """Emit allowlisted spans. Agent, IVR, and third-party turns do not become admissions."""
    body = text or ""
    digest = file_hash or hashlib.sha256(body.encode("utf-8")).hexdigest()
    lang = language or _language(body)
    quality = {
        "evidence_type": "evidence_quality",
        "source_id": source_id,
        "source_kind": source_kind,
        "speaker": speaker,
        "language": lang,
        "span_found": False,
        "extractor_version": EXTRACTOR_VERSION,
        "known_time": known_time,
        "source_sha256": digest,
    }
    if speaker != "customer":
        return [quality]
    if source_kind == "note" and not _CUSTOMER_NOTE.search(body):
        return [quality]
    if PROTECTED.search(body):
        return [quality]
    spans = []
    for evidence_type, pattern in CLAIM_PATTERNS:
        match = pattern.search(body)
        if not match:
            continue
        spans.append(
            {
                "evidence_type": evidence_type,
                "source_id": source_id,
                "source_kind": source_kind,
                "speaker": speaker,
                "language": lang,
                "start": match.start(),
                "end": match.end(),
                "span": body[match.start() : match.end()],
                "extractor_version": EXTRACTOR_VERSION,
                "known_time": known_time,
                "source_sha256": digest,
            }
        )
    quality["span_found"] = bool(spans)
    return spans + [quality]


def _language(text: str) -> str:
    if re.search(r"[àâäéèêëïîôùûüç]|appel|paiement|client", text, re.IGNORECASE):
        return "fr"
    return "en"
