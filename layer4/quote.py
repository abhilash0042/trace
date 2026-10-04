"""Read a stored card. This module does not approve or dispatch."""

from __future__ import annotations

from layer4.accept import dispatch_from_layer2, quote_card

__all__ = ["answer_from_card", "dispatch_from_layer2", "is_card_question", "quote_card"]

_CARD_QUESTION = (
    "what should i do",
    "what do i do",
    "what should the collector",
    "next step",
    "next action",
    "next best action",
)


def is_card_question(text: str) -> bool:
    low = " ".join((text or "").lower().split())
    return any(phrase in low for phrase in _CARD_QUESTION)


def answer_from_card(question: str, card: dict) -> str | None:
    """Layer 2 may quote the stored title. It may not accept or dispatch."""
    if not is_card_question(question):
        return None
    return quote_card(card)
