"""Accept CRM edges only when the whole group stays compatible."""

from __future__ import annotations

import re


def _suffix(value: str | None) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    token = re.sub(r"[^A-Z]", "", str(value).upper())
    return token or None


def _compatible(left: list[dict], right: list[dict]) -> bool:
    people = left + right
    dobs = {person["dob"] for person in people if person["dob"]}
    if len(dobs) > 1:
        return False
    suffixes = {_suffix(person["suffix"]) for person in people if _suffix(person["suffix"])}
    if "JR" in suffixes and "SR" in suffixes:
        return False
    hashes = {person["hash"] for person in people if person["hash"]}
    return len(hashes) <= 1


def assign_clusters(edges: list[tuple[str, str, str]], profiles: dict[str, dict]) -> tuple[dict[str, str], list[tuple[str, str, str]]]:
    """Return member -> cluster anchor, and the edges that were refused.

    The anchor is the smallest CRM id in the accepted group. A refused edge
    does not merge the two sides.
    """
    parent = {person_id: person_id for person_id in profiles}

    def find(person_id: str) -> str:
        while parent[person_id] != person_id:
            parent[person_id] = parent[parent[person_id]]
            person_id = parent[person_id]
        return person_id

    groups: dict[str, list[str]] = {person_id: [person_id] for person_id in profiles}
    refused: list[tuple[str, str, str]] = []
    for left, right, method in edges:
        if left not in profiles or right not in profiles or left == right:
            refused.append((left, right, method))
            continue
        left_root = find(left)
        right_root = find(right)
        if left_root == right_root:
            continue
        left_people = [profiles[member] for member in groups[left_root]]
        right_people = [profiles[member] for member in groups[right_root]]
        if not _compatible(left_people, right_people):
            refused.append((left, right, method))
            continue
        if left_root > right_root:
            left_root, right_root = right_root, left_root
        parent[right_root] = left_root
        groups[left_root].extend(groups.pop(right_root))
    anchors = {member: min(groups[find(member)]) for member in profiles}
    return anchors, refused
