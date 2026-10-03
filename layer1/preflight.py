"""Check the local release without downloading it."""

from __future__ import annotations

import hashlib
from pathlib import Path

from layer1.config import PINNED_ZIP_BYTES, PINNED_ZIP_SHA256, Settings
from layer1.source_catalog import CATALOG


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_preflight(settings: Settings) -> dict:
    """Return a report. A missing release is a failed preflight, not a download."""
    source = settings.source_dir
    report: dict = {
        "source_dir": str(source),
        "source_present": source.is_dir(),
        "archive_verification": "not_available",
        "missing_files": [],
        "status": "failed",
    }
    zip_path = source.parent / "maple_collections_release.zip"
    if zip_path.is_file():
        size = zip_path.stat().st_size
        digest = _sha256(zip_path)
        report["archive_verification"] = "verified" if digest == PINNED_ZIP_SHA256 and size == PINNED_ZIP_BYTES else "mismatch"
        report["archive_sha256"] = digest
        report["archive_bytes"] = size
    if not source.is_dir():
        report["reason"] = "extracted release folder is not on this machine"
        return report
    manifest = source / "MANIFEST.csv"
    report["manifest_present"] = manifest.is_file()
    missing = [rel for _name, rel, _kind, _rows in CATALOG if not (source / rel).exists()]
    report["missing_files"] = missing
    report["status"] = "ok" if manifest.is_file() and not missing else "failed"
    if missing:
        report["reason"] = "release folder is missing required tables"
    return report
