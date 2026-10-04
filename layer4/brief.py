"""One sentence from the last recorded call. The model may only confirm phrases that were said.

The card's action, hour and channel stay with the rules. This adds what the customer
already agreed, disputed or refused, so the collector does not open blind.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "openai/gpt-oss-120b"

_SENTENCE = re.compile(r"^[A-Z].*\.$")


def _keys() -> list[str]:
    """The backup key takes over when the first one is rate-limited."""
    found = {}
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if value.strip():
                found[name.strip()] = value.strip()
    for name in ("GROQ_API_KEY", "GROQ_API_KEY_BACKUP"):
        if os.environ.get(name):
            found[name] = os.environ[name]
    return [found[name] for name in ("GROQ_API_KEY", "GROQ_API_KEY_BACKUP") if found.get(name)]


def _key() -> str | None:
    keys = _keys()
    return keys[0] if keys else None


def brief_last_call(turns: list[dict]) -> str:
    """A sentence naming who spoke and what was agreed. Empty when nothing holds up."""
    said = [t for t in turns if (t.get("text") or "").strip()]
    if not said or _key() is None:
        return ""
    dialogue = "\n".join(f"{t.get('speaker', 'unknown')}: {t['text'].strip()}" for t in said)[:6000]
    reply = _complete(
        [
            {
                "role": "system",
                "content": (
                    "You brief a collections agent before a call. Reply with one sentence of at most 30 words. "
                    "Name who spoke and what they agreed, disputed, refused, or promised. "
                    "Use only words supported by the transcript. If nothing was agreed or disputed, reply NONE."
                ),
            },
            {"role": "user", "content": dialogue},
        ]
    )
    sentence = (reply.choices[0].message.content or "").strip().strip('"')
    sentence = sentence.splitlines()[-1].strip() if sentence else ""
    if not sentence or sentence.upper() == "NONE" or not _SENTENCE.match(sentence):
        return ""
    if re.search(r"\b(Yes|No)\b", sentence):
        return ""
    if not _supported(sentence, dialogue):
        return ""
    return sentence


_ORDINALS = {
    "1": "first", "2": "second", "3": "third", "4": "fourth", "5": "fifth",
    "6": "sixth", "7": "seventh", "8": "eighth", "9": "ninth", "10": "tenth",
    "15": "fifteenth", "20": "twentieth", "30": "thirtieth", "31": "thirty-first",
}


def _complete(messages: list[dict]):
    """Try each key. A rate limit falls through to the next one."""
    from groq import Groq, RateLimitError

    last = None
    for key in _keys():
        try:
            return Groq(api_key=key).chat.completions.create(
                model=MODEL, temperature=0, max_tokens=1500, messages=messages
            )
        except RateLimitError as exc:
            last = exc
    if last:
        raise last
    raise RuntimeError("no Groq key is configured")


_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def _supported(sentence: str, dialogue: str) -> bool:
    """Every number and weekday in the sentence was spoken, as a digit or as a word."""
    spoken = dialogue.lower()
    for raw in re.findall(r"\d[\d,]*", sentence):
        token = raw.replace(",", "")
        if token in spoken or _ORDINALS.get(token.lstrip("0"), "\u0000") in spoken:
            continue
        return False
    for day in _WEEKDAYS:
        if re.search(rf"\b{day}\b", sentence.lower()) and not re.search(rf"\b{day}\b", spoken):
            return False
    return True


def brief_for_case(con, case_id: str | None) -> str:
    if not case_id:
        return ""
    row = con.execute(
        """
        SELECT file_path FROM call_transcripts
        WHERE case_id = ? ORDER BY call_start_ts DESC LIMIT 1
        """,
        [case_id],
    ).fetchone()
    if row is None:
        return ""
    path = ROOT / "maple_data" / "maple_collections_release" / "files" / row[0]
    if not path.exists():
        return ""
    payload = json.loads(path.read_text(encoding="utf-8"))
    return brief_last_call(payload.get("turns") or [])
