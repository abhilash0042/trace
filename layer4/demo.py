"""Publish the feature file, score the labels, and write one live card."""

from __future__ import annotations

import json
from pathlib import Path

from layer2.gold import quebec_broken_promises
from layer3.definitions import AS_OF, DEFINITION_VERSION, RELEASE_ID, compute_features
from layer3.publish import FEATURE_DIR, publish_features
from layer3.text_score import score_labels
from layer3.voice import measure_voice
from layer4.accept import DecisionStore
from layer4.card import assemble
from layer4.load import load_context, open_release, rpc_hours

ROOT = Path(__file__).resolve().parents[1]
LIVE_JS = ROOT / "frontend" / "templates" / "live_decision.js"
RESULT = FEATURE_DIR / "demo_result.json"


def main() -> None:
    scores = score_labels()
    FEATURE_DIR.mkdir(parents=True, exist_ok=True)
    (FEATURE_DIR / "text_scores.json").write_text(json.dumps(scores, indent=2), encoding="utf-8")
    con = open_release()
    try:
        voice = measure_voice(con)
        hours = rpc_hours(con)
        publish_features(con, voice=voice, text_scores=scores, rpc=hours)
        _parity(con)
        _quebec(con)
        demo_id = _demo_id(con)
        ceased_id = _ceased_id(con)
        demo = assemble(load_context(con, demo_id))
        ceased = assemble(load_context(con, ceased_id))
        store = DecisionStore(FEATURE_DIR / "store")
        store.accept(demo, send=False)
        blocked = store.dispatch(demo, stops_now=True)
        _write_live(demo, ceased)
        result = {
            "demo_golden_id": demo_id,
            "ceased_golden_id": ceased_id,
            "title": demo["title"],
            "do": demo["do"],
            "reach": demo["reach"],
            "you": demo["you"],
            "policy": demo["policy"],
            "why_has_unlinked": "2,842 cases" in demo["why"],
            "ceased_reach_empty": ceased["reach"] == "",
            "ceased_title": ceased["title"],
            "dispatch_after_cease": blocked["status"],
            "simulated_rows": len(store.simulated_rows()),
            "dialer_rows": len(store.dialer_rows()),
            "for_dialer": demo["stored"]["for_dialer"],
            "hour_table_top": max(
                [row for row in hours if 17 <= row["hour"] <= 20],
                key=lambda row: (row["rate"], row["hour"]),
            ),
            "voice_files": voice["files"],
            "voice_hours": voice["hours"],
            "note_rows": scores["notes"]["rows"],
            "transcript_rows": scores["transcripts"]["rows"],
            "card_has_62": "62.1" in json.dumps({k: demo[k] for k in ("title", "do", "reach", "you", "why", "rules", "policy")}),
            "card_has_test_cell": "test_cell" in json.dumps({k: demo[k] for k in ("title", "do", "reach", "you", "why", "rules", "policy", "branches")}),
        }
        RESULT.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2))
    finally:
        con.close()


def _parity(con) -> None:
    row = con.execute("SELECT golden_id FROM gold.c360_customer ORDER BY golden_id LIMIT 1").fetchone()
    first = compute_features(row[0], AS_OF, AS_OF, RELEASE_ID, DEFINITION_VERSION, con=con)
    second = compute_features(row[0], AS_OF, AS_OF, RELEASE_ID, DEFINITION_VERSION, con=con)
    if first != second:
        raise SystemExit("compute_features is not stable")
    stored = con.execute(
        f"""
        SELECT max_current_dpd
        FROM read_parquet('{(FEATURE_DIR / "person_current.parquet").as_posix()}')
        WHERE golden_id = ?
        """,
        [row[0]],
    ).fetchone()
    if (stored[0] is None) != (first["values"]["max_current_dpd"] is None):
        raise SystemExit("parquet null does not match compute_features")
    columns = [item[0].lower() for item in con.execute(
        f"DESCRIBE SELECT * FROM read_parquet('{(FEATURE_DIR / 'person_current.parquet').as_posix()}')"
    ).fetchall()]
    forbidden = ("gender", "marital", "citizenship", "household", "dependant", "newcomer", "accessibility", "vulnerability", "audio", "accent")
    leaked = [name for name in columns if any(token in name for token in forbidden)]
    if leaked:
        raise SystemExit(f"feature file has protected columns: {leaked}")


def _quebec(con) -> None:
    ids = quebec_broken_promises(con)
    if len(ids) != 4470:
        raise SystemExit(f"Quebec count is {len(ids)}, expected 4470")
    con.execute("CREATE TEMP TABLE qc_ids(golden_id VARCHAR)")
    con.executemany("INSERT INTO qc_ids VALUES (?)", [(item,) for item in ids])
    mismatch = con.execute(
        f"""
        SELECT count(*)
        FROM qc_ids q
        JOIN gold.c360_customer c ON c.golden_id = q.golden_id
        JOIN read_parquet('{(FEATURE_DIR / "person_current.parquet").as_posix()}') f
          ON f.golden_id = q.golden_id
        WHERE (c.max_dpd_primary_open IS NULL) IS DISTINCT FROM (f.max_current_dpd IS NULL)
        """
    ).fetchone()[0]
    if mismatch:
        raise SystemExit(f"{mismatch} Quebec DPD nulls disagree")


def _demo_id(con) -> str:
    con.execute("CREATE TEMP TABLE IF NOT EXISTS qc_ids(golden_id VARCHAR)")
    found = con.execute(
        f"""
        SELECT c.golden_id
        FROM qc_ids q
        JOIN gold.c360_customer c ON c.golden_id = q.golden_id
        JOIN read_parquet('{(FEATURE_DIR / "person_current.parquet").as_posix()}') f
          ON f.golden_id = c.golden_id
        WHERE c.identity_status = 'crm_anchored'
          AND c.cease_contact IS NOT TRUE
          AND c.deceased IS NOT TRUE
          AND c.bankruptcy IS NOT TRUE
          AND c.consumer_proposal IS NOT TRUE
          AND c.worst_open_case_id IS NOT NULL
          AND c.time_zone_status = 'known'
          AND f.promise_break_count_prior BETWEEN 1 AND 2
          AND coalesce(f.outbound_attempts_7d, 0) < 3
        ORDER BY c.golden_id
        LIMIT 1
        """
    ).fetchone()
    if found is None:
        raise SystemExit("no workable Quebec file with one or two broken promises")
    return found[0]


def _ceased_id(con) -> str:
    row = con.execute(
        """
        SELECT golden_id
        FROM gold.c360_customer
        WHERE cease_contact IS TRUE AND identity_status = 'crm_anchored'
        ORDER BY golden_id
        LIMIT 1
        """
    ).fetchone()
    if row is None:
        raise SystemExit("no ceased customer")
    return row[0]


def _write_live(demo: dict, ceased: dict) -> None:
    def visible(card: dict) -> dict:
        return {
            "golden_id": card["stored"]["golden_id"],
            "title": card["title"],
            "do": card["do"],
            "reach": card["reach"],
            "you": card["you"],
            "branches": card["branches"],
            "why": card["why"],
            "rules": card["rules"],
            "policy": card["policy"],
        }

    LIVE_JS.write_text(
        "TRACE.decision = " + json.dumps(visible(demo), ensure_ascii=True) + ";\n"
        "TRACE.ceased = " + json.dumps(visible(ceased), ensure_ascii=True) + ";\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
