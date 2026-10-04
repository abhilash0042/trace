"""The reach model: one feature definition, no protected attributes, and the card uses it."""

import unittest

import duckdb

from layer4.card import assemble, next_best_hour, pick_hour
from layer4.reach import FEATURES, PROTECTED, feature_sql, live_probes_sql


def _ctx(scores):
    return {
        "golden_id": "G1",
        "as_of": "2026-09-28",
        "release_id": "layer1-asof-2026-09-28-r2",
        "feature_set_version": "feature_set_v1",
        "features": {"outbound_attempts_7d": 0, "max_current_dpd": 40, "promise_break_count_prior": 0},
        "hardship_facts": {},
        "programs": [],
        "rpc_hours": [{"hour": 18, "rate": 60.0, "attempts": 1000}],
        "agents": [
            {
                "agent_id": "A1", "languages": ["EN"], "certified": True, "load": 1, "capacity": 10,
                "shift_date": "2026-09-28", "start_local": "09:00", "end_local": "21:00", "absent": False,
            }
        ],
        "reach_scores": scores,
        "time_zone_status": "known",
    }


class ReachFeatureTest(unittest.TestCase):
    def test_no_protected_attribute(self):
        self.assertFalse(PROTECTED & set(FEATURES))

    def test_training_and_live_share_the_definition(self):
        con = duckdb.connect()
        con.execute(
            """
            CREATE TABLE contact_history AS
            SELECT 'C1' AS crm_customer_id, TIMESTAMP '2026-09-20 18:00:00' AS contact_ts_local,
                   18 AS contact_hour_local, TRUE AS rpc_flag, 'outbound' AS direction,
                   'call' AS channel, 'call' AS channel_v2
            """
        )
        con.execute("CREATE TABLE probes AS SELECT 1 AS probe_id, 'C1' AS cust, DATE '2026-09-28' AS day, 18 AS hour, 1 AS dow, 1 AS rpc")
        train_sql = feature_sql("probes", "contact_history", "2026-09-28")
        live_sql = feature_sql(live_probes_sql("C1", "2026-09-28"), "contact_history", "2026-09-28")
        self.assertEqual(
            [row[0] for row in con.execute(f"DESCRIBE {train_sql}").fetchall()],
            [row[0] for row in con.execute(f"DESCRIBE {live_sql}").fetchall()],
        )
        row = dict(zip(FEATURES, con.execute(f"SELECT {', '.join(FEATURES)} FROM ({train_sql})").fetchone()))
        self.assertEqual(row["calls_90d"], 1)
        self.assertEqual(row["rpc_hour_90d"], 1)

    def test_the_probe_day_and_inbound_calls_are_invisible(self):
        con = duckdb.connect()
        con.execute(
            """
            CREATE TABLE contact_history AS
            SELECT * FROM (VALUES
              ('C1', TIMESTAMP '2026-09-20 18:00:00', 18, TRUE, 'outbound', 'call', 'call'),
              ('C1', TIMESTAMP '2026-09-28 18:00:00', 18, TRUE, 'outbound', 'call', 'call'),
              ('C1', TIMESTAMP '2026-09-19 18:00:00', 18, TRUE, 'inbound', 'call', 'call'),
              ('C1', TIMESTAMP '2026-09-18 18:00:00', 18, TRUE, 'outbound', 'email', 'email')
            ) t(crm_customer_id, contact_ts_local, contact_hour_local, rpc_flag, direction, channel, channel_v2)
            """
        )
        probes = "(SELECT 1 AS probe_id, 'C1' AS cust, DATE '2026-09-28' AS day, 18 AS hour, 1 AS dow)"
        sql = feature_sql(probes, "contact_history", "2026-09-28")
        row = dict(zip(FEATURES, con.execute(f"SELECT {', '.join(FEATURES)} FROM ({sql})").fetchone()))
        self.assertEqual(row["calls_90d"], 1)
        self.assertEqual(row["rpc_hour_90d"], 1)


class ReachCardTest(unittest.TestCase):
    def test_best_hour_beats_the_book_default(self):
        scores = [{"hour": h, "p": 0.3, "calls_30d": 10, "rpc_30d": 3, "calls_hour_90d": 0, "rpc_hour_90d": 0, "calls_90d": 10, "book_hour_dow_rate": 0.4} for h in range(9, 21)]
        scores = [row for row in scores if row["hour"] != 10]
        scores.append({"hour": 10, "p": 0.8, "calls_30d": 10, "rpc_30d": 8, "calls_hour_90d": 5, "rpc_hour_90d": 4, "calls_90d": 10, "book_hour_dow_rate": 0.4})
        ctx = _ctx(scores)
        self.assertEqual(pick_hour(ctx), 10)
        card = assemble(ctx)
        self.assertIn("10:00", card["title"])
        self.assertIn("Reached on 4 of 5 calls at 10:00 in the last 90 days.", card["why"])
        visible = card["title"] + card["why"] + card["reach"]
        self.assertNotIn("0.8", visible)
        self.assertNotIn("62.1", visible)

    def test_low_reach_switches_channel(self):
        scores = [{"hour": h, "p": 0.05, "calls_30d": 10, "rpc_30d": 0, "calls_hour_90d": 4, "rpc_hour_90d": 0, "calls_90d": 10, "book_hour_dow_rate": 0.4} for h in range(9, 21)]
        card = assemble(_ctx(scores))
        self.assertEqual(card["stored"]["action_kind"], "email")

    def test_no_answer_moves_to_the_next_best_hour(self):
        scores = [{"hour": h, "p": 0.3, "calls_30d": 10, "rpc_30d": 3, "calls_hour_90d": 0, "rpc_hour_90d": 0, "calls_90d": 10, "book_hour_dow_rate": 0.4} for h in range(9, 21)]
        scores = [dict(row, p=0.9) if row["hour"] == 20 else row for row in scores]
        ctx = _ctx(scores)
        ctx["forced_hour"] = 10
        self.assertEqual(next_best_hour(ctx, 10), 20)

    def test_very_high_self_cure_sends_a_message(self):
        ctx = _ctx([{"hour": 18, "p": 0.7, "calls_30d": 10, "rpc_30d": 7, "calls_hour_90d": 4, "rpc_hour_90d": 3, "calls_90d": 10, "book_hour_dow_rate": 0.6}])
        ctx["bank_scores"] = {"self_cure_band": "very_high"}
        card = assemble(ctx)
        self.assertEqual(card["stored"]["action_kind"], "email")
        self.assertIn("without a call", card["why"])

    def test_a_likely_broken_promise_is_said_in_plain_words(self):
        ctx = _ctx([{"hour": 18, "p": 0.7, "calls_30d": 10, "rpc_30d": 7, "calls_hour_90d": 4, "rpc_hour_90d": 3, "calls_90d": 10, "book_hour_dow_rate": 0.6}])
        ctx["bank_scores"] = {"ptp_break_band": "high"}
        card = assemble(ctx)
        self.assertEqual(card["stored"]["action_kind"], "call")
        self.assertIn("likely to break", card["why"])

    def test_an_untried_hour_cannot_outrank_a_proven_one(self):
        scores = [{"hour": h, "p": 0.9, "calls_30d": 4, "rpc_30d": 4, "calls_hour_90d": 0, "rpc_hour_90d": 0, "calls_90d": 4, "book_hour_dow_rate": 0.6} for h in range(9, 21)]
        scores.append({"hour": 17, "p": 0.7, "calls_30d": 4, "rpc_30d": 3, "calls_hour_90d": 2, "rpc_hour_90d": 2, "calls_90d": 4, "book_hour_dow_rate": 0.6})
        card = assemble(_ctx(scores))
        self.assertIn("17:00", card["title"])

    def test_an_open_promise_is_a_reminder(self):
        ctx = _ctx([{"hour": 18, "p": 0.7, "calls_30d": 4, "rpc_30d": 3, "calls_hour_90d": 2, "rpc_hour_90d": 2, "calls_90d": 4, "book_hour_dow_rate": 0.6}])
        ctx["promise_state"] = {"open_ahead": 1, "next_due": "2026-10-02"}
        card = assemble(ctx)
        self.assertEqual(card["stored"]["action_kind"], "email")
        self.assertIn("promise is open", card["title"])
        self.assertIn("due 2026-10-02", card["why"])

    def test_a_broken_promise_with_a_high_band_asks_for_a_date(self):
        ctx = _ctx([{"hour": 18, "p": 0.7, "calls_30d": 4, "rpc_30d": 3, "calls_hour_90d": 2, "rpc_hour_90d": 2, "calls_90d": 4, "book_hour_dow_rate": 0.6}])
        ctx["features"]["promise_break_count_prior"] = 1
        ctx["bank_scores"] = {"ptp_break_band": "high"}
        card = assemble(ctx)
        self.assertIn("broken promise", card["title"])
        self.assertIn("date and an amount", card["do"])

    def test_the_matching_skill_wins_the_tie(self):
        from layer4.card import agent_for

        ctx = _ctx([])
        ctx["hardship_facts"] = {"dpd": 120}
        ctx["agents"] = [
            {**ctx["agents"][0], "agent_id": "A-LOW", "skill_late": 1},
            {**ctx["agents"][0], "agent_id": "A-HIGH", "skill_late": 5},
        ]
        self.assertEqual(agent_for(ctx, 18)["agent_id"], "A-HIGH")

    def test_a_hold_ignores_the_score(self):
        ctx = _ctx([{"hour": 10, "p": 0.9, "calls_30d": 1, "rpc_30d": 1, "calls_hour_90d": 1, "rpc_hour_90d": 1, "calls_90d": 1, "book_hour_dow_rate": 0.4}])
        ctx["features"]["cease_contact"] = True
        card = assemble(ctx)
        self.assertEqual(card["stored"]["action_kind"], "hold")
        self.assertEqual(card["reach"], "")


if __name__ == "__main__":
    unittest.main()
