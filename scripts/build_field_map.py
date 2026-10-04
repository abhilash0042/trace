"""Build docs/SOURCE_FIELD_MAP.md from the schema catalog already in DATA_SCHEMA.md."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
text = (ROOT / "docs" / "DATA_SCHEMA.md").read_text(encoding="utf-8")
parts = re.split(r"^### `([^`]+)`", text, flags=re.M)
out = [
    "# Source field map",
    "",
    "Mapped from `docs/DATA_SCHEMA.md`, which was built from the release `schema.json`.",
    "The extracted release folder is not on this machine, so these names have not been re-read from the CSV headers in this run.",
    "A column that is not listed here is unavailable. Do not invent a substitute.",
    "",
]
index = 1
tables = 0
while index + 1 < len(parts):
    name, body = parts[index], parts[index + 1]
    index += 2
    tables += 1
    out.append(f"## {name}")
    out.append("")
    out.append("| Logical field | File column | Type | Key | Sensitivity | Meaning |")
    out.append("|---|---|---|---|---|---|")
    for line in body.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        column = cells[0].strip("`")
        out.append(
            f"| {name}.{column} | {column} | {cells[1]} | {cells[2]} | {cells[3]} | {cells[4]} |"
        )
    out.append("")
(ROOT / "docs" / "SOURCE_FIELD_MAP.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"tables={tables}")
