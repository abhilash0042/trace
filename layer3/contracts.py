"""Load the card contract and the feature registry, and refuse a bad card."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CARD_PATH = ROOT / "contracts" / "decision_card.yaml"
REGISTRY_PATH = ROOT / "contracts" / "feature_registry.yaml"

PHONE_DIGITS = re.compile(r"\d{7,}")


class CardError(ValueError):
    """The card is not allowed on a collector plate."""


def load_yaml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None
    if yaml is not None:
        loaded = yaml.safe_load(text)
        if not isinstance(loaded, dict):
            raise CardError(f"{path.name} did not load as a map")
        return loaded
    return _simple_yaml(text)


def load_card_contract() -> dict:
    return load_yaml(CARD_PATH)


def load_registry() -> dict:
    registry = load_yaml(REGISTRY_PATH)
    names = [row["name"] for row in registry["features"]]
    if len(names) != len(set(names)):
        raise CardError("feature registry has a duplicate name")
    return registry


def feature_names() -> set[str]:
    return {row["name"] for row in load_registry()["features"]}


def _visible_strings(card: dict, fields: list[str]) -> list[str]:
    found: list[str] = []

    def walk(value) -> None:
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    for field in fields:
        walk(card.get(field))
    return found


def validate_card(card: dict, registry: dict | None = None) -> None:
    contract = load_card_contract()
    registry = registry or load_registry()
    version = (card.get("stored") or {}).get("feature_set_version")
    known = {row["version"] for row in registry["features"]}
    known.add(registry["feature_set_version"])
    if version not in known:
        raise CardError(f"feature-set version {version!r} is not in the registry")
    if (card.get("stored") or {}).get("release_id") != contract["release_id"]:
        raise CardError("release id does not match the card contract")
    visible = "\n".join(_visible_strings(card, contract["visible_fields"])).lower()
    for token in contract["forbidden_visible"]:
        if token.lower() in visible:
            raise CardError(f"visible text contains {token}")
    action = (card.get("stored") or {}).get("action_kind")
    reach = card.get("reach") or ""
    if action == "hold" and (reach.strip() or PHONE_DIGITS.search(reach)):
        raise CardError("a hold card cannot carry a reach line")
    if action in contract["digital_action_kinds"] and "stay on the file" in (card.get("you") or "").lower():
        raise CardError("a digital action cannot assign a collector")
    if action == "hold" and card.get("branches"):
        raise CardError("a hold card has no softer channel")


def _simple_yaml(text: str) -> dict:
    """Enough YAML for the two contracts: maps, lists, and scalars."""
    root: dict = {}
    stack: list[tuple[int, object]] = [(-1, root)]
    pending_key: str | None = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if line.startswith("- "):
            item_text = line[2:]
            if not isinstance(parent, list):
                raise CardError(f"list item outside a list: {line}")
            if ":" in item_text and not item_text.startswith(("'", '"')):
                key, value = _split_pair(item_text)
                item: dict = {}
                item[key] = _scalar(value) if value != "" else {}
                parent.append(item)
                stack.append((indent, item))
                if value == "":
                    pending_key = key
            else:
                parent.append(_scalar(item_text))
            continue
        key, value = _split_pair(line)
        if isinstance(parent, dict):
            if value == "":
                # The next deeper line decides list or map. Default to a list
                # when the contract uses "- " items, which both files do.
                container: object = []
                parent[key] = container
                stack.append((indent, container))
            else:
                parent[key] = _scalar(value)
        pending_key = None
    return root


def _split_pair(line: str) -> tuple[str, str]:
    key, _, value = line.partition(":")
    return key.strip(), value.strip()


def _scalar(value: str):
    if value in ("", "~", "null"):
        return None
    if value in ("true", "false"):
        return value == "true"
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value
