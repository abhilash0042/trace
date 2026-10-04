"""Runtime settings. The salt file is never committed."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PINNED_ZIP_SHA256 = "450703a5f5f131c1bca656ea4933b88aa8761d708369bdba5e4ed36dd7a932db"
PINNED_ZIP_BYTES = 2_306_265_774
PINNED_ARCHIVE_COMMIT = "7e82d2eb8f09eb46547da4beb6e1c5dc9e6b108f"
AS_OF_DATE = "2026-09-28"
IDENTITY_RULE_VERSION = "layer1-v4.0"
PARSER_VERSION = "parser-v4.0"
PIPELINE_VERSION = "0.1.0"


@dataclass(frozen=True)
class Settings:
    source_dir: Path
    work_dir: Path
    out_dir: Path
    temp_dir: Path
    salt_file: Path
    as_of_date: str = AS_OF_DATE
    duckdb_memory_limit: str = "4GB"
    duckdb_threads: int = 4
    archive_sha256: str = PINNED_ZIP_SHA256
    archive_commit: str = PINNED_ARCHIVE_COMMIT

    @classmethod
    def from_env(cls) -> "Settings":
        source = Path(os.environ.get("SOURCE_DIR", ROOT / "maple_data" / "maple_collections_release"))
        work = Path(os.environ.get("WORK_DIR", ROOT / "work"))
        out = Path(os.environ.get("OUT_DIR", ROOT / "out"))
        temp = Path(os.environ.get("TEMP_DIR", ROOT / "work" / "tmp"))
        salt = Path(os.environ.get("IDENTITY_SALT_FILE", ROOT / "work" / "identity_salt"))
        return cls(source_dir=source, work_dir=work, out_dir=out, temp_dir=temp, salt_file=salt)
