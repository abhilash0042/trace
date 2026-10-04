"""Run every released benchmark question through the Layer 2 engine.

Writes benchmark_answers.csv. Does not read labels/benchmark_dev_answers.csv.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from layer2.answer import answer_question
from layer2.connect import DATA, connect

QUESTIONS = DATA / "benchmark_questions.csv"
OUT = ROOT / "out" / "benchmark_answers.csv"


def main() -> None:
    rows = list(csv.DictReader(QUESTIONS.open(encoding="utf-8")))
    con = connect()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["question_id", "answer", "sql_or_sources", "refused"],
        )
        writer.writeheader()
        for row in rows:
            result = answer_question(
                con,
                row["question_text"],
                row.get("metric_id") or "",
                row.get("as_of_date") or "2026-09-28",
            )
            writer.writerow(
                {
                    "question_id": row["question_id"],
                    "answer": result.answer,
                    "sql_or_sources": result.sql_or_sources,
                    "refused": "true" if result.refused else "false",
                }
            )
            print(row["question_id"], "refused" if result.refused else "ok", flush=True)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
