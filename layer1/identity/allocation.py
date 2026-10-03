"""Stable golden ids. The salt never enters a manifest or a log line."""

from __future__ import annotations

import hashlib


def _length_prefixed(value: str) -> bytes:
    raw = value.encode("utf-8")
    return len(raw).to_bytes(4, "big") + raw


def golden_id(salt: str, anchor_key: str) -> str:
    """G- plus SHA-256 of a versioned length-prefixed salt and anchor.

    Names, phones, and postal codes are not inputs. The same anchor always
    returns the same id for a given salt.
    """
    payload = b"v1" + _length_prefixed(salt) + _length_prefixed(anchor_key)
    return "G-" + hashlib.sha256(payload).hexdigest()
