"""Write the current feature parquet from the same SQL the live card uses."""

from __future__ import annotations

import json
from pathlib import Path

from layer2.connect import CURRENT
from layer3.definitions import AS_OF, DEFINITION_VERSION, RELEASE_ID, feature_select

ROOT = Path(__file__).resolve().parents[1]
FEATURE_DIR = ROOT / "out" / "features" / "feature_set_v1"


def publish_features(con, voice: dict | None = None, text_scores: dict | None = None, rpc: list | None = None) -> Path:
    FEATURE_DIR.mkdir(parents=True, exist_ok=True)
    path = FEATURE_DIR / "person_current.parquet"
    quoted = path.as_posix()
    select = feature_select(AS_OF, None)
    wrapped = f"""
    SELECT
      golden_id,
      DATE '{AS_OF}' AS as_of,
      '{RELEASE_ID}' AS source_snapshot_id,
      '{DEFINITION_VERSION}' AS definition_version,
      'current_reconstruction' AS observation,
      * EXCLUDE (golden_id)
    FROM ({select})
    """
    con.execute(f"COPY ({wrapped}) TO '{quoted}' (FORMAT PARQUET)")
    pointer = json.loads(CURRENT.read_text(encoding="utf-8"))
    note = {
        "feature_set_version": DEFINITION_VERSION,
        "observation": "current_reconstruction",
        "historical_features_enabled": False,
        "contact_scheduling_enabled": False,
        "business_as_of": AS_OF,
        "source_release_id": RELEASE_ID,
        "layer1_manifest_sha256": pointer.get("manifest_sha256"),
        "voice": voice,
        "text_scores": text_scores,
        "rpc_by_hour": rpc,
        "audio_columns": [],
    }
    (FEATURE_DIR / "FEATURE_RELEASE.json").write_text(json.dumps(note, indent=2), encoding="utf-8")
    return path
