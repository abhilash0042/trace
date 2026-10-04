"""Policy quotes the card is allowed to use."""

from __future__ import annotations

import re

ATTEMPT_SOURCE = "POL-COLL-001 §5.2"
ATTEMPT_QUOTE = "A maximum of 3 outbound call attempts in any rolling 7 days."
HARDSHIP_POLICY = "POL-COLL-004 v4.2"
HOLD_SOURCE = "POL-COLL-001 §7.3"
UNLINKED_CASES = 2842
UNLINKED_OVERDUE_CAD = "6404.69"


def attempt_cap() -> int:
    """The cap is the number written in the quoted section."""
    match = re.search(r"\d+", ATTEMPT_QUOTE)
    if match is None:
        raise RuntimeError("POL-COLL-001 §5.2 did not name a number")
    return int(match.group(0))
