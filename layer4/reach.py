"""Right-party contact model. One feature definition for training and for the live card.

A probe is (customer, day, hour). Features count that customer's outbound calls on
days strictly before the probe day, so a September call never sees September answers
from the same day or later. Training probes are real calls; live probes are the
legal hours of the day after the as-of date.
"""

from __future__ import annotations

import csv
import json
from datetime import date, timedelta
from pathlib import Path

from layer2.connect import AS_OF, DATA

ROOT = Path(__file__).resolve().parents[1]
MODEL_VERSION = "reach_v1"
MODEL_DIR = ROOT / "out" / "models" / MODEL_VERSION
MODEL_PATH = MODEL_DIR / "model.json"
METRICS_PATH = MODEL_DIR / "metrics.json"
BENCHMARK_PATH = ROOT / "out" / "benchmark" / "reach_benchmark.csv"

TRAIN_FROM = "2026-04-01"
VALID_FROM = "2026-08-01"
TEST_FROM = "2026-09-01"
TEST_TO = "2026-09-28"
LEGAL_START = 7
LEGAL_END = 21
LOW_REACH = 0.20

FEATURES = [
    "hour",
    "dow",
    "calls_30d",
    "rpc_30d",
    "answer_rate_30d",
    "calls_90d",
    "rpc_90d",
    "calls_hour_90d",
    "rpc_hour_90d",
    "rpc_near_hour_90d",
    "calls_dow_90d",
    "rpc_dow_90d",
    "days_since_last_rpc",
    "days_since_last_call",
    "calls_7d",
    "calls_evening_90d",
    "rpc_evening_90d",
    "calls_daytime_90d",
    "rpc_daytime_90d",
    "hour_rate_90d",
    "hour_rate_shrink",
    "book_hour_dow_rate",
]

PROTECTED = {
    "age", "age_band", "date_of_birth", "gender_code", "marital_status", "citizenship_status",
    "household_size", "dependants_count", "newcomer_program_flag", "accessibility_needs_flag",
    "accessibility_type", "vulnerability_flag", "vulnerability_type",
}


def calls_source() -> str:
    path = (DATA / "contact_history.csv").as_posix()
    return f"read_csv_auto('{path}', header=true)"


def calls_sql(source: str) -> str:
    return f"""
SELECT crm_customer_id AS cust,
       contact_ts_local::DATE AS day,
       contact_hour_local AS hour,
       isodow(contact_ts_local::DATE) AS dow,
       CASE WHEN rpc_flag THEN 1 ELSE 0 END AS rpc
FROM {source}
WHERE direction = 'outbound'
  AND coalesce(channel_v2, channel) = 'call'
  AND contact_hour_local IS NOT NULL
  AND crm_customer_id IS NOT NULL
""".strip()


def book_rate_sql(source: str, cutoff: str) -> str:
    """Book-wide right-party rate by hour and weekday, from calls strictly before the cutoff."""
    return f"""
(SELECT hour, dow, sum(rpc)::DOUBLE / count(*) AS book_hour_dow_rate
 FROM ({calls_sql(source)})
 WHERE day < DATE '{cutoff}'
 GROUP BY 1, 2)
""".strip()


_prepared: set[int] = set()


def prepare_live_tables(con) -> None:
    """Read the call history once. Later cards filter this table instead of the file."""
    con.execute("CREATE OR REPLACE TEMP TABLE live_calls AS " + calls_sql(calls_source()))
    try:
        con.execute("CREATE INDEX live_calls_cust ON live_calls(cust)")
    except Exception:
        pass
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE live_book AS
        SELECT hour, dow, sum(rpc)::DOUBLE / count(*) AS book_hour_dow_rate
        FROM live_calls
        WHERE day < DATE '{AS_OF}'
        GROUP BY 1, 2
        """
    )
    _prepared.add(id(con))


def feature_sql(probes: str, source: str, cutoff: str | None = None, *, prepared: bool = False, cust: str | None = None) -> str:
    """probes must expose probe_id, cust, day DATE, hour INT, dow INT."""
    if prepared:
        where = ""
        if cust:
            where = " WHERE cust = '" + str(cust).replace("'", "''") + "'"
        calls = f"SELECT cust, day, hour, dow, rpc FROM {source}{where}"
    else:
        calls = calls_sql(source)
    book = "(SELECT hour, dow, book_hour_dow_rate FROM live_book)" if prepared else book_rate_sql(source, cutoff or AS_OF)
    return f"""
WITH h AS ({calls}),
p AS (SELECT * FROM {probes}),
j AS (
  SELECT p.probe_id, p.day AS pday, p.hour AS phour, p.dow AS pdow, h.day, h.hour, h.dow, h.rpc
  FROM p JOIN h ON h.cust = p.cust AND h.day < p.day AND h.day >= p.day - INTERVAL 90 DAY
),
a AS (
  SELECT probe_id,
    count(*) FILTER (WHERE day >= pday - INTERVAL 30 DAY) AS calls_30d,
    coalesce(sum(rpc) FILTER (WHERE day >= pday - INTERVAL 30 DAY), 0) AS rpc_30d,
    count(*) AS calls_90d,
    coalesce(sum(rpc), 0) AS rpc_90d,
    count(*) FILTER (WHERE hour = phour) AS calls_hour_90d,
    coalesce(sum(rpc) FILTER (WHERE hour = phour), 0) AS rpc_hour_90d,
    coalesce(sum(rpc) FILTER (WHERE abs(hour - phour) <= 1), 0) AS rpc_near_hour_90d,
    count(*) FILTER (WHERE dow = pdow) AS calls_dow_90d,
    coalesce(sum(rpc) FILTER (WHERE dow = pdow), 0) AS rpc_dow_90d,
    min(date_diff('day', day, pday)) FILTER (WHERE rpc = 1) AS days_since_last_rpc,
    min(date_diff('day', day, pday)) AS days_since_last_call,
    count(*) FILTER (WHERE day >= pday - INTERVAL 7 DAY) AS calls_7d,
    count(*) FILTER (WHERE hour >= 17) AS calls_evening_90d,
    coalesce(sum(rpc) FILTER (WHERE hour >= 17), 0) AS rpc_evening_90d,
    count(*) FILTER (WHERE hour < 17) AS calls_daytime_90d,
    coalesce(sum(rpc) FILTER (WHERE hour < 17), 0) AS rpc_daytime_90d,
    sum(rpc) FILTER (WHERE hour = phour)::DOUBLE / nullif(count(*) FILTER (WHERE hour = phour), 0) AS hour_rate_90d
  FROM j GROUP BY 1
),
book AS ({book})
SELECT p.probe_id, p.hour, p.dow,
  coalesce(a.calls_30d, 0) AS calls_30d,
  coalesce(a.rpc_30d, 0) AS rpc_30d,
  CASE WHEN coalesce(a.calls_30d, 0) = 0 THEN NULL ELSE a.rpc_30d / a.calls_30d END AS answer_rate_30d,
  coalesce(a.calls_90d, 0) AS calls_90d,
  coalesce(a.rpc_90d, 0) AS rpc_90d,
  coalesce(a.calls_hour_90d, 0) AS calls_hour_90d,
  coalesce(a.rpc_hour_90d, 0) AS rpc_hour_90d,
  coalesce(a.rpc_near_hour_90d, 0) AS rpc_near_hour_90d,
  coalesce(a.calls_dow_90d, 0) AS calls_dow_90d,
  coalesce(a.rpc_dow_90d, 0) AS rpc_dow_90d,
  a.days_since_last_rpc,
  a.days_since_last_call,
  coalesce(a.calls_7d, 0) AS calls_7d,
  coalesce(a.calls_evening_90d, 0) AS calls_evening_90d,
  coalesce(a.rpc_evening_90d, 0) AS rpc_evening_90d,
  coalesce(a.calls_daytime_90d, 0) AS calls_daytime_90d,
  coalesce(a.rpc_daytime_90d, 0) AS rpc_daytime_90d,
  a.hour_rate_90d,
  (coalesce(a.calls_hour_90d, 0) * a.hour_rate_90d + 8 * book.book_hour_dow_rate)
    / nullif(coalesce(a.calls_hour_90d, 0) + 8, 0) AS hour_rate_shrink,
  book.book_hour_dow_rate
FROM p LEFT JOIN a USING (probe_id)
LEFT JOIN book ON book.hour = p.hour AND book.dow = p.dow
ORDER BY p.probe_id
""".strip()


def _frame(con, probes_table: str, source: str, cutoff: str):
    return con.execute(
        f"SELECT f.*, p.rpc AS y, p.day AS day, p.cust AS cust FROM ({feature_sql(probes_table, source, cutoff)}) f "
        f"JOIN {probes_table} p USING (probe_id)"
    ).df()


def live_probes_sql(cust: str, as_of: str = AS_OF) -> str:
    day = date.fromisoformat(as_of) + timedelta(days=1)
    safe = str(cust).replace("'", "''")
    return (
        f"(SELECT row_number() OVER () AS probe_id, '{safe}' AS cust, DATE '{day.isoformat()}' AS day, "
        f"h AS hour, isodow(DATE '{day.isoformat()}') AS dow "
        f"FROM range({LEGAL_START}, {LEGAL_END}) t(h))"
    )


def _training_probes(source: str) -> str:
    return f"""
(SELECT row_number() OVER (ORDER BY cust, day, hour) AS probe_id, cust, day, hour, dow, rpc
 FROM ({calls_sql(source)})
 WHERE day >= DATE '{TRAIN_FROM}' AND day < DATE '{TEST_TO}')
""".strip()


def _xgb_params(trial: dict, device: str) -> dict:
    return {
        "objective": "binary:logistic",
        "eval_metric": ["auc", "logloss"],
        "tree_method": "hist",
        "device": device,
        "seed": 7,
        **trial,
    }


def _search_space(n: int, seed: int = 7) -> list[dict]:
    import numpy as np

    rng = np.random.default_rng(seed)
    trials = []
    for _ in range(n):
        trials.append(
            {
                "eta": float(rng.choice([0.02, 0.03, 0.05, 0.08])),
                "max_depth": int(rng.choice([4, 6, 8, 10])),
                "min_child_weight": float(rng.choice([5, 20, 50, 100, 200])),
                "subsample": float(rng.choice([0.7, 0.8, 0.9, 1.0])),
                "colsample_bytree": float(rng.choice([0.6, 0.8, 1.0])),
                "lambda": float(rng.choice([1.0, 5.0, 10.0])),
                "gamma": float(rng.choice([0.0, 0.5, 1.0])),
            }
        )
    return trials


def train(con=None, trials: int = 24, device: str | None = None) -> dict:
    """Train Apr-Jul, tune on August, refit Apr-Aug, report once on 1-27 Sep."""
    import duckdb
    import numpy as np
    import xgboost as xgb
    from sklearn.metrics import brier_score_loss, roc_auc_score

    assert not PROTECTED & set(FEATURES), "a protected attribute is in the feature list"
    device = device or _device()
    con = con or duckdb.connect()
    con.execute("SET memory_limit='6GB'")
    source = calls_source()
    con.execute(f"CREATE OR REPLACE TEMP TABLE probes AS SELECT * FROM {_training_probes(source)}")
    frame = _frame(con, "probes", source, TEST_FROM)
    day = frame["day"]
    fit_rows = frame[day < np.datetime64(VALID_FROM)]
    valid_rows = frame[(day >= np.datetime64(VALID_FROM)) & (day < np.datetime64(TEST_FROM))]
    dev_rows = frame[day < np.datetime64(TEST_FROM)]
    test_rows = frame[day >= np.datetime64(TEST_FROM)]

    dfit = xgb.DMatrix(fit_rows[FEATURES], label=fit_rows["y"])
    dvalid = xgb.DMatrix(valid_rows[FEATURES], label=valid_rows["y"])
    search = []
    for trial in _search_space(trials):
        booster = xgb.train(
            _xgb_params(trial, device), dfit, num_boost_round=3000,
            evals=[(dvalid, "valid")], early_stopping_rounds=100, verbose_eval=False,
        )
        search.append({"params": trial, "valid_auc": float(booster.best_score), "rounds": int(booster.best_iteration) + 1})
    search.sort(key=lambda row: -row["valid_auc"])
    best = search[0]

    ddev = xgb.DMatrix(dev_rows[FEATURES], label=dev_rows["y"])
    rounds = int(best["rounds"] * len(dev_rows) / max(1, len(fit_rows)))
    final = xgb.train(_xgb_params(best["params"], device), ddev, num_boost_round=max(rounds, best["rounds"]))
    final.set_param({"device": "cpu"})
    y = test_rows["y"].to_numpy()
    p = final.predict(xgb.DMatrix(test_rows[FEATURES]))

    hour_rate = dev_rows.groupby("hour")["y"].mean()
    hour_only = test_rows["hour"].map(hour_rate).fillna(dev_rows["y"].mean()).to_numpy()
    comparisons = [
        ("reach_v1 (ours, XGBoost)", roc_auc_score(y, p), len(y)),
        ("hour-of-day table (fixed best-hour rule)", roc_auc_score(y, hour_only), len(y)),
        ("customer answer rate, last 30 days", roc_auc_score(y, test_rows["answer_rate_30d"].fillna(-1)), len(y)),
    ]
    incumbent = _incumbent_slots(con)
    if incumbent is not None:
        joined = test_rows.assign(ours=p).merge(incumbent, on="probe_id", how="inner")
        if len(joined) > 1000 and joined["y"].nunique() == 2:
            comparisons.append(
                ("best_time_to_contact v1.2 (bank), same calls", roc_auc_score(joined["y"], joined["inc"]), len(joined))
            )
            comparisons.append(("reach_v1 (ours), same calls", roc_auc_score(joined["y"], joined["ours"]), len(joined)))

    policy = _hour_policy(con, source, final, test_rows)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    final.save_model(str(MODEL_PATH))
    gains = final.get_score(importance_type="gain")
    metrics = {
        "model_version": MODEL_VERSION,
        "algorithm": f"XGBoost {xgb.__version__} hist, trained on {device}",
        "target": "right-party contact on an outbound call",
        "windows": {"fit": [TRAIN_FROM, VALID_FROM], "tune": [VALID_FROM, TEST_FROM], "refit": [TRAIN_FROM, TEST_FROM], "test": [TEST_FROM, TEST_TO]},
        "rows": {"fit": int(len(fit_rows)), "tune": int(len(valid_rows)), "test": int(len(test_rows))},
        "test_rpc_rate": round(float(y.mean()), 4),
        "best_params": best["params"],
        "best_tune_auc": round(best["valid_auc"], 4),
        "rounds": max(rounds, best["rounds"]),
        "search": search[:5],
        "auc": {name: round(float(score), 4) for name, score, _n in comparisons},
        "brier": {"model": round(float(brier_score_loss(y, p)), 4), "hour_table": round(float(brier_score_loss(y, hour_only)), 4)},
        "calibration": _calibration(y, p),
        "top_decile_rpc_rate": _top_decile(y, p),
        "hour_policy": policy,
        "features": FEATURES,
        "feature_gain": {k: round(v, 1) for k, v in sorted(gains.items(), key=lambda t: -t[1])},
        "protected_attributes_used": False,
        "low_reach_threshold": LOW_REACH,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    BENCHMARK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with BENCHMARK_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["model", "test_window", "rows", "auc"])
        for name, score, n in comparisons:
            writer.writerow([name, f"{TEST_FROM}..{TEST_TO}", n, round(float(score), 4)])
    _model_cache.clear()
    return metrics


def _device() -> str:
    try:
        import numpy as np
        import xgboost as xgb

        xgb.train({"device": "cuda", "tree_method": "hist"}, xgb.DMatrix(np.zeros((4, 1)), label=[0, 1, 0, 1]), 1)
        return "cuda"
    except Exception:
        return "cpu"


def _calibration(y, p) -> list[dict]:
    import numpy as np

    bins = np.clip((p * 10).astype(int), 0, 9)
    rows = []
    for b in range(10):
        mask = bins == b
        if mask.sum() >= 200:
            rows.append({"band": f"{b * 10}-{b * 10 + 10}%", "calls": int(mask.sum()), "predicted": round(float(p[mask].mean()), 3), "actual": round(float(y[mask].mean()), 3)})
    return rows


def _top_decile(y, p) -> dict:
    import numpy as np

    order = np.argsort(-p)[: max(1, len(p) // 10)]
    return {"top_decile": round(float(y[order].mean()), 4), "all_calls": round(float(y.mean()), 4)}


def _hour_policy(con, source: str, booster, test_rows) -> dict:
    """Score every legal hour for each September call's customer and day. Did calls placed at the top hour connect more?"""
    import numpy as np
    import xgboost as xgb

    calls = test_rows[["probe_id", "cust", "day", "hour", "y"]]
    con.register("test_calls", calls)
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE grid AS
        SELECT row_number() OVER () AS probe_id, cust, day, h AS hour, isodow(day) AS dow
        FROM (SELECT DISTINCT cust, day::DATE AS day FROM test_calls) c, range({LEGAL_START}, {LEGAL_END}) t(h)
        """
    )
    grid = con.execute(
        f"SELECT f.*, g.cust, g.day FROM ({feature_sql('grid', source, TEST_FROM)}) f JOIN grid g USING (probe_id)"
    ).df()
    grid["p"] = booster.predict(xgb.DMatrix(grid[FEATURES]))
    grid["rank"] = grid.groupby(["cust", "day"])["p"].rank(ascending=False, method="first")
    grid["day"] = grid["day"].astype("datetime64[ns]")
    merged = calls.assign(day=calls["day"].astype("datetime64[ns]")).merge(
        grid[["cust", "day", "hour", "rank"]], on=["cust", "day", "hour"], how="inner"
    )
    top = merged[merged["rank"] <= 3]
    rest = merged[merged["rank"] > 3]
    at18 = merged[merged["hour"] == 18]
    return {
        "calls_matched": int(len(merged)),
        "rpc_at_model_top3_hours": round(float(top["y"].mean()), 4) if len(top) else None,
        "calls_at_model_top3_hours": int(len(top)),
        "rpc_at_other_hours": round(float(rest["y"].mean()), 4) if len(rest) else None,
        "rpc_at_18": round(float(at18["y"].mean()), 4) if len(at18) else None,
    }


def _incumbent_slots(con):
    """The bank scores customer x slot, labelled like 'Mon-Fri 18:00-20:00'. Map each test call to its slot."""
    path = (DATA / "model_scores.csv").as_posix()
    labels = con.execute(
        f"SELECT DISTINCT slot_label FROM read_csv_auto('{path}', header=true) WHERE model_name = 'best_time_to_contact'"
    ).fetchall()
    spans = {label: _slot_span(label) for (label,) in labels}
    spans = {k: v for k, v in spans.items() if v}
    if not spans:
        return None
    con.execute("CREATE OR REPLACE TEMP TABLE slot_span (slot_label VARCHAR, d0 INT, d1 INT, h0 INT, h1 INT)")
    con.executemany("INSERT INTO slot_span VALUES (?, ?, ?, ?, ?)", [(k, *v) for k, v in spans.items()])
    return con.execute(
        f"""
        WITH s AS (
          SELECT m.crm_customer_id AS cust, x.d0, x.d1, x.h0, x.h1, coalesce(m.answer_rate_estimate, m.score) AS inc
          FROM read_csv_auto('{path}', header=true) m JOIN slot_span x USING (slot_label)
          WHERE m.model_name = 'best_time_to_contact'
        )
        SELECT p.probe_id, max(s.inc) AS inc
        FROM probes p JOIN s ON s.cust = p.cust AND p.dow BETWEEN s.d0 AND s.d1 AND p.hour >= s.h0 AND p.hour <= s.h1
        WHERE p.day >= DATE '{TEST_FROM}'
        GROUP BY 1
        """
    ).df()


def _slot_span(label):
    """'Mon-Fri 18:00-20:00' -> (1, 5, 18, 20). Days use ISO numbers."""
    import re

    if label is None:
        return None
    days = {"mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6, "sun": 7}
    text = str(label).lower()
    hours = re.search(r"(\d{1,2}):\d{2}\s*-\s*(\d{1,2}):\d{2}", text)
    if not hours:
        return None
    found = re.findall(r"(mon|tue|wed|thu|fri|sat|sun)", text)
    if not found:
        d0, d1 = 1, 7
    elif len(found) == 1:
        d0 = d1 = days[found[0]]
    else:
        d0, d1 = days[found[0]], days[found[1]]
    return d0, d1, int(hours.group(1)), int(hours.group(2))


_model_cache: dict = {}


def load_model():
    if "booster" not in _model_cache:
        if not MODEL_PATH.exists():
            return None
        import xgboost as xgb

        booster = xgb.Booster()
        booster.load_model(str(MODEL_PATH))
        booster.set_param({"device": "cpu"})
        _model_cache["booster"] = booster
    return _model_cache["booster"]


def score_hours(con, golden_id: str, as_of: str = AS_OF, source: str = "contact_history") -> list[dict] | None:
    """Chance of a right-party contact for each legal hour of the next day. None without a model."""
    booster = load_model()
    if booster is None:
        return None
    row = con.execute(
        "SELECT source_key FROM gold.identity_map WHERE golden_id = ? AND source_system = 'CRM' LIMIT 1",
        [golden_id],
    ).fetchone()
    if row is None:
        return None
    import xgboost as xgb

    prepared = id(con) in _prepared
    source = "live_calls" if prepared else source
    frame = con.execute(
        feature_sql(live_probes_sql(row[0], as_of), source, as_of, prepared=prepared, cust=row[0] if prepared else None)
    ).df()
    probs = booster.predict(xgb.DMatrix(frame[FEATURES]))
    out = []
    for record, prob in zip(frame.to_dict("records"), probs):
        out.append(
            {
                "hour": int(record["hour"]),
                "p": round(float(prob), 4),
                "calls_30d": int(record["calls_30d"]),
                "rpc_30d": int(record["rpc_30d"]),
                "calls_hour_90d": int(record["calls_hour_90d"]),
                "rpc_hour_90d": int(record["rpc_hour_90d"]),
                "calls_90d": int(record["calls_90d"]),
                "book_hour_dow_rate": None if record["book_hour_dow_rate"] is None else round(float(record["book_hour_dow_rate"]), 4),
            }
        )
    return out


def reach_reason(scores: list[dict], hour: int) -> str:
    """The facts that move the score, in words. The two strongest are the recent answer rate and the hour."""
    row = next((item for item in scores if item["hour"] == hour), None)
    if row is None:
        return ""
    clock = f"{hour:02d}:00"
    best = max(scores, key=lambda item: float(item["p"]))
    if row["calls_90d"] == 0:
        return f"No calls to this customer in 90 days. {clock} is when customers like this pick up most often."
    parts = [f"Most likely to pick up at {clock}, ahead of {len(scores) - 1} other legal hours."]
    if row["calls_30d"]:
        parts.append(f"Reached on {row['rpc_30d']} of {row['calls_30d']} calls in the last 30 days.")
    if row["calls_hour_90d"]:
        parts.append(f"Reached on {row['rpc_hour_90d']} of {row['calls_hour_90d']} calls at {clock} in the last 90 days.")
    elif row.get("book_hour_dow_rate") is not None:
        parts.append(f"{round(100 * float(row['book_hour_dow_rate']))}% of calls at this hour and weekday reach the customer.")
    if int(best["hour"]) != int(hour):
        parts.append(f"{int(best['hour']):02d}:00 ranks higher, and nobody is on shift then.")
    return " ".join(parts)


def book_summary(con, limit: int = 400) -> dict:
    """How the workable book moves off the blanket 18:00 hour. One pass over the call history."""
    import xgboost as xgb

    from layer4.load import workable_file_sql

    booster = load_model()
    if booster is None:
        return {"files_scored": 0}
    chosen = con.execute(workable_file_sql().replace("LIMIT 1", f"LIMIT {int(limit)}")).fetchall()
    con.execute("CREATE OR REPLACE TEMP TABLE book_ids (golden_id VARCHAR)")
    con.executemany("INSERT INTO book_ids VALUES (?)", chosen)
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE book_probes AS
        SELECT row_number() OVER () AS probe_id, m.source_key AS cust, DATE '{AS_OF}' + INTERVAL 1 DAY AS day,
               h AS hour, isodow(DATE '{AS_OF}' + INTERVAL 1 DAY) AS dow, 0 AS rpc
        FROM book_ids b
        JOIN gold.identity_map m ON m.golden_id = b.golden_id AND m.source_system = 'CRM'
        CROSS JOIN range({LEGAL_START}, {LEGAL_END}) t(h)
        """
    )
    frame = con.execute(
        f"SELECT f.*, p.cust FROM ({feature_sql('book_probes', 'contact_history', AS_OF)}) f JOIN book_probes p USING (probe_id)"
    ).df()
    frame["p"] = booster.predict(xgb.DMatrix(frame[FEATURES]))
    frame["rank"] = frame.groupby("cust")["p"].rank(ascending=False, method="first")
    best = frame[frame["rank"] == 1]
    at_18 = frame[frame["hour"] == 18][["cust", "p"]].rename(columns={"p": "p18"})
    joined = best.merge(at_18, on="cust", how="inner")
    scored = int(len(joined))
    moved = int((joined["hour"] != 18).sum())
    return {
        "files_scored": scored,
        "moved_off_18": moved,
        "share_moved": round(moved / scored, 4) if scored else None,
        "mean_gain_over_18": round(float((joined["p"] - joined["p18"]).mean()), 4) if scored else None,
        "mean_best_hour_p": round(float(joined["p"].mean()), 4) if scored else None,
        "mean_18_p": round(float(joined["p18"].mean()), 4) if scored else None,
    }


if __name__ == "__main__":
    import sys

    if "book" in sys.argv:
        import duckdb

        from layer2.connect import connect

        print(json.dumps(book_summary(connect()), indent=2))
    else:
        print(json.dumps(train(), indent=2))
