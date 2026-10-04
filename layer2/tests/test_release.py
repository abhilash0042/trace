"""The Layer 1 pin. A bad pointer, hash, or path is refused without opening the book."""

import tempfile
import unittest
from pathlib import Path

from layer2.connect import (
    EXPECTED_ARCHIVE_SHA256,
    EXPECTED_C360_ROWS,
    EXPECTED_RELEASE_ID,
    ReleaseError,
    _require_release,
    _verify_hashes,
)


def _good():
    return {
        "release_id": EXPECTED_RELEASE_ID,
        "status": "valid",
        "gate_A": True,
        "as_of_date": "2026-09-28",
        "source": {"archive_sha256": EXPECTED_ARCHIVE_SHA256},
        "products": [{"name": "c360_customer", "rows": EXPECTED_C360_ROWS}],
    }


class ReleasePinTest(unittest.TestCase):
    def test_the_pinned_release_is_accepted(self):
        pointer = {"release_id": EXPECTED_RELEASE_ID}
        _require_release(pointer, _good(), EXPECTED_C360_ROWS)

    def test_a_wrong_pin_is_refused(self):
        pointer = {"release_id": EXPECTED_RELEASE_ID}
        good = _good()
        cases = [
            ("wrong id", {**pointer, "release_id": "other"}, good, EXPECTED_C360_ROWS),
            ("degraded", pointer, {**good, "status": "degraded"}, EXPECTED_C360_ROWS),
            ("gate off", pointer, {**good, "gate_A": False}, EXPECTED_C360_ROWS),
            ("as-of", pointer, {**good, "as_of_date": "2026-09-27"}, EXPECTED_C360_ROWS),
            ("sha", pointer, {**good, "source": {"archive_sha256": "0" * 64}}, EXPECTED_C360_ROWS),
            ("count", pointer, good, EXPECTED_C360_ROWS - 1),
        ]
        for name, bad_pointer, manifest, rows in cases:
            with self.assertRaises(ReleaseError, msg=name):
                _require_release(bad_pointer, manifest, rows)

    def test_a_bad_hash_and_a_path_escape_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "x.parquet").write_bytes(b"not a parquet file")
            with self.assertRaises(ReleaseError):
                _verify_hashes(
                    root,
                    {"products": [{"name": "x", "path": "x.parquet", "sha256": "0" * 64}]},
                )
            with self.assertRaises(ReleaseError):
                _verify_hashes(
                    root,
                    {"products": [{"name": "x", "path": "../x.parquet", "sha256": "0" * 64}]},
                )


if __name__ == "__main__":
    unittest.main()
