"""Voice is a profile. It is not a feature."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOICE = ROOT / "maple_data" / "maple_collections_release" / "data" / "voice_samples.csv"

PROFILE_NOTE = (
    "2,000 files, 47.38 hours, 1,686 at 8 kHz, 314 at 16 kHz, "
    "593 mono, 1,407 stereo, PCM16"
)


def measure_voice(con) -> dict:
    path = VOICE.as_posix()
    row = con.execute(
        f"""
        SELECT count(*) AS n,
               round(sum(try_cast(duration_sec AS DOUBLE)) / 3600, 2) AS hours,
               count(*) FILTER (WHERE try_cast(sample_rate_hz AS INTEGER) = 8000) AS rate_8k,
               count(*) FILTER (WHERE try_cast(sample_rate_hz AS INTEGER) = 16000) AS rate_16k,
               count(*) FILTER (WHERE try_cast(channels AS INTEGER) = 1) AS mono,
               count(*) FILTER (WHERE try_cast(channels AS INTEGER) = 2) AS stereo,
               min(try_cast(bit_depth AS INTEGER)) AS bit_depth,
               count(*) FILTER (WHERE nullif(trim(cast(transcript_id AS VARCHAR)), '') IS NOT NULL) AS with_transcript
        FROM read_csv_auto('{path}', header=true, all_varchar=true)
        """
    ).fetchone()
    return {
        "files": row[0],
        "hours": float(row[1]),
        "rate_8khz": row[2],
        "rate_16khz": row[3],
        "mono": row[4],
        "stereo": row[5],
        "bit_depth": row[6],
        "with_transcript_id": row[7],
        "profile": PROFILE_NOTE,
        "used_by_ranker": False,
        "used_by_sentence": False,
    }
