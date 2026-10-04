"""Read a stored card. This module does not approve or dispatch."""

from __future__ import annotations

from layer4.accept import dispatch_from_layer2, quote_card

__all__ = ["quote_card", "dispatch_from_layer2"]
