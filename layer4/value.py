"""What a contact is worth, measured on Jun-Aug and checked on September.

A channel's value is the share of contacts followed by a payment, times the average
amount collected on a call, minus the unit cost. The amount is taken from calls
because only calls record one. Channels were not assigned at random, so this is an
association and the card says so.
"""

from __future__ import annotations

import json
from pathlib import Path

from layer2.connect import DATA

ROOT = Path(__file__).resolve().parents[1]
WINDOW_FROM = "2026-06-01"
WINDOW_TO = "2026-09-01"
CHECK_TO = "2026-09-28"
VALUE_PATH = ROOT / "out" / "models" / "reach_v1" / "channel_value.json"

PAID = "payment_taken_flag OR link_payment_flag OR app_payment_after_contact_flag"


def measure(con, source: str | None = None) -> dict:
    src = source or f"read_csv_auto('{(DATA / 'contact_history.csv').as_posix()}', header=true)"
    amount = con.execute(
        f"""
        SELECT avg(payment_amount)
        FROM {src}
        WHERE direction = 'outbound' AND coalesce(channel_v2, channel) = 'call'
          AND payment_amount > 0
          AND contact_ts_local >= TIMESTAMP '{WINDOW_FROM}' AND contact_ts_local < TIMESTAMP '{WINDOW_TO}'
        """
    ).fetchone()[0]
    rows = con.execute(
        f"""
        SELECT coalesce(channel_v2, channel) AS ch,
               count(*) AS n,
               avg(contact_cost_cad) AS unit_cost,
               avg(CASE WHEN {PAID} THEN 1 ELSE 0 END) AS paid_rate
        FROM {src}
        WHERE direction = 'outbound'
          AND contact_ts_local >= TIMESTAMP '{WINDOW_FROM}' AND contact_ts_local < TIMESTAMP '{WINDOW_TO}'
          AND coalesce(channel_v2, channel) IN ('call', 'sms', 'email')
        GROUP BY 1
        """
    ).fetchall()
    channels = {}
    for ch, n, unit_cost, paid_rate in rows:
        value = float(paid_rate) * float(amount) - float(unit_cost)
        channels[ch] = {
            "contacts": int(n),
            "paid_rate": round(float(paid_rate), 4),
            "unit_cost_cad": round(float(unit_cost), 3),
            "expected_value_cad": round(value, 2),
        }
    best = max(channels, key=lambda ch: channels[ch]["expected_value_cad"])
    return {
        "window": [WINDOW_FROM, WINDOW_TO],
        "amount_basis": "average payment_amount on calls where money was taken",
        "average_payment_cad": round(float(amount), 2),
        "assignment": "channels were not randomly assigned; treat as an association",
        "channels": channels,
        "best_channel": best,
    }


def check_september(con, source: str | None = None) -> dict:
    """The rates on the month the measurement never saw. Direction should hold."""
    src = source or f"read_csv_auto('{(DATA / 'contact_history.csv').as_posix()}', header=true)"
    rows = con.execute(
        f"""
        SELECT coalesce(channel_v2, channel) AS ch, count(*) AS n,
               avg(CASE WHEN {PAID} THEN 1 ELSE 0 END) AS paid_rate
        FROM {src}
        WHERE direction = 'outbound'
          AND contact_ts_local >= TIMESTAMP '{WINDOW_TO}' AND contact_ts_local < TIMESTAMP '{CHECK_TO}'
          AND coalesce(channel_v2, channel) IN ('call', 'sms', 'email')
        GROUP BY 1
        """
    ).fetchall()
    return {ch: {"contacts": int(n), "paid_rate": round(float(rate), 4)} for ch, n, rate in rows}


def save(con) -> dict:
    measured = measure(con)
    measured["september_check"] = check_september(con)
    VALUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    VALUE_PATH.write_text(json.dumps(measured, indent=2), encoding="utf-8")
    return measured


_cache: dict = {}


def best_channel() -> str:
    if "best" not in _cache:
        if not VALUE_PATH.exists():
            _cache["best"] = "email"
        else:
            _cache["best"] = json.loads(VALUE_PATH.read_text(encoding="utf-8"))["best_channel"]
    return _cache["best"]


def value_reason() -> str:
    if not VALUE_PATH.exists():
        return ""
    data = json.loads(VALUE_PATH.read_text(encoding="utf-8"))
    winner = data["best_channel"]
    row = data["channels"][winner]
    call = data["channels"].get("call")
    if call is None:
        return ""
    return (
        f"A {winner} is followed by a payment {round(100 * row['paid_rate'])}% of the time "
        f"and costs {row['unit_cost_cad']:.2f} CAD. A call is followed by one "
        f"{round(100 * call['paid_rate'])}% of the time and costs {call['unit_cost_cad']:.2f} CAD. "
        "Channels were not assigned at random, so this is an association."
    )
