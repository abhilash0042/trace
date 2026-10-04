"""Accept stores the card. Dispatch is simulated, and the dialer stays empty."""

from __future__ import annotations

import json
from pathlib import Path

from layer4.card import plate_fields


class DecisionStore:
    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.accepted_path = self.directory / "accepted.jsonl"
        self.dispatch_path = self.directory / "simulated_dispatch.jsonl"
        self.dialer_path = self.directory / "dialer.jsonl"
        self.current_path = self.directory / "current.json"

    def accept(self, card: dict, *, send: bool = True, stops_now: bool = False) -> dict:
        key = card["stored"]["execution_key"]
        existing = _find(self.dispatch_path, key)
        if existing is not None:
            self.remember(card, "accepted")
            return existing
        record = {
            "visible": plate_fields(card),
            "stored": dict(card["stored"]),
            "status": "accepted",
        }
        _append(self.accepted_path, record)
        if not send:
            record["status"] = "accepted_unsent"
            self.remember(card, "accepted")
            return record
        dispatched = self.dispatch(card, stops_now=stops_now)
        self.remember(card, "accepted")
        return dispatched

    def remember(self, card: dict, status: str) -> dict:
        """The item both rooms read. A later replace overwrites this one object."""
        record = {"status": status, "visible": plate_fields(card), "stored": dict(card["stored"])}
        self.current_path.write_text(json.dumps(record, ensure_ascii=True), encoding="utf-8")
        return record

    def current(self) -> dict | None:
        if not self.current_path.exists():
            return None
        return json.loads(self.current_path.read_text(encoding="utf-8"))

    def dispatch(self, card: dict, *, stops_now: bool = False) -> dict:
        key = card["stored"]["execution_key"]
        if stops_now or card["stored"].get("action_kind") == "hold":
            record = {"execution_key": key, "status": "invalidated", "simulated": False}
            _append(self.dispatch_path, record)
            return record
        existing = _find(self.dispatch_path, key)
        if existing is not None:
            return existing
        if card["stored"].get("for_dialer"):
            raise RuntimeError("contact_scheduling_enabled is false. Refusing a dialer row.")
        record = {
            "execution_key": key,
            "status": "simulated_dispatch",
            "simulated": True,
            "channel": "call" if card["stored"].get("action_kind") == "call" else card["stored"].get("action_kind"),
            "agent": card["stored"].get("collector_id"),
            "for_dialer": False,
        }
        _append(self.dispatch_path, record)
        return record

    def dialer_rows(self) -> list[dict]:
        if not self.dialer_path.exists():
            return []
        return _read(self.dialer_path)

    def simulated_rows(self) -> list[dict]:
        return [row for row in _read(self.dispatch_path) if row.get("simulated") is True]


def quote_card(card: dict) -> str:
    """Layer 2 may read this sentence. It may not dispatch."""
    return card["title"]


def dispatch_from_layer2(*_args, **_kwargs):
    raise PermissionError("Layer 2 does not approve or dispatch")


def _append(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=True) + "\n")


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _find(path: Path, key: str) -> dict | None:
    for row in _read(path):
        if row.get("execution_key") == key and row.get("simulated") is True:
            return row
    return None
