"""Score the extractor on the public 500 note labels and 500 transcript labels."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from layer3.text_extract import extract_spans

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "maple_data" / "maple_collections_release"
LABELS = RELEASE / "labels"
DATA = RELEASE / "data"

CLASSES = ("income_disruption", "dispute", "resolution_preference", "cease_request")


def score_labels(con: duckdb.DuckDBPyConnection | None = None) -> dict:
    owns = con is None
    if owns:
        con = duckdb.connect()
    notes = _score_notes(con)
    transcripts = _score_transcripts(con)
    if owns:
        con.close()
    return {"extractor_version": "allowlist-v1", "notes": notes, "transcripts": transcripts}


def _score_notes(con: duckdb.DuckDBPyConnection) -> dict:
    lab = (LABELS / "agent_notes_labels_public_500.csv").as_posix()
    notes = (DATA / "agent_notes.csv").as_posix()
    rows = con.execute(
        f"""
        SELECT l.note_id, n.note_text, n.last_edited_ts,
               l.label_hardship, l.label_dispute, l.label_cease_request, l.label_ptp_mentioned
        FROM read_csv_auto('{lab}', header=true) l
        JOIN read_csv_auto('{notes}', header=true) n ON n.note_id = l.note_id
        """
    ).fetchall()
    pairs = []
    for note_id, text, edited, hardship, dispute, cease, ptp in rows:
        known = "unknown" if edited not in (None, "") else "known"
        spans = extract_spans(
            text or "",
            source_id=note_id,
            source_kind="note",
            speaker="customer",
            known_time=known,
        )
        predicted = {item["evidence_type"] for item in spans}
        gold = {
            "income_disruption": hardship in ("clear", "possible"),
            "dispute": bool(dispute),
            "resolution_preference": bool(ptp),
            "cease_request": bool(cease),
        }
        pairs.append((gold, predicted))
    return _metrics(pairs, len(rows))


def _score_transcripts(con: duckdb.DuckDBPyConnection) -> dict:
    lab = (LABELS / "call_transcripts_labels_public_500.csv").as_posix()
    calls = (DATA / "call_transcripts.csv").as_posix()
    rows = con.execute(
        f"""
        SELECT cast(l.transcript_id AS VARCHAR), t.file_path, t.language,
               l.label_hardship, l.label_dispute, l.label_cease_request, l.label_ptp_mentioned
        FROM read_csv_auto('{lab}', header=true, sample_size=-1) l
        JOIN read_csv_auto('{calls}', header=true) t
          ON cast(t.transcript_id AS VARCHAR) = cast(l.transcript_id AS VARCHAR)
        """
    ).fetchall()
    pairs = []
    root = RELEASE / "files"
    for transcript_id, file_path, language, hardship, dispute, cease, ptp in rows:
        predicted: set[str] = set()
        for turn in _file_turns(root / str(file_path)):
            speaker = (turn.get("speaker") or "").lower()
            spans = extract_spans(
                turn.get("text") or "",
                source_id=str(transcript_id),
                source_kind="transcript",
                speaker=speaker if speaker in ("customer", "agent", "third_party", "ivr") else "agent",
                language=language,
            )
            predicted.update(item["evidence_type"] for item in spans)
        gold = {
            "income_disruption": hardship in ("clear", "possible"),
            "dispute": bool(dispute),
            "resolution_preference": bool(ptp),
            "cease_request": bool(cease),
        }
        pairs.append((gold, predicted))
    return _metrics(pairs, len(rows))


def _file_turns(path: Path) -> list[dict]:
    if not path.exists():
        return []
    loaded = json.loads(path.read_text(encoding="utf-8"))
    turns = loaded.get("turns") if isinstance(loaded, dict) else None
    return turns if isinstance(turns, list) else []


def _metrics(pairs: list[tuple[dict, set[str]]], n: int) -> dict:
    table = {}
    for name in CLASSES:
        tp = fp = fn = 0
        for gold, predicted in pairs:
            hit = name in predicted
            truth = bool(gold[name])
            if hit and truth:
                tp += 1
            elif hit and not truth:
                fp += 1
            elif truth and not hit:
                fn += 1
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        table[name] = {
            "precision": precision,
            "recall": recall,
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }
    return {"rows": n, "per_class": table}
