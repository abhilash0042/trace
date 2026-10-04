"""Certified SQL keeps the grain, the open book, and the exam-day cutoff."""

import unittest

from layer2.period import SEP
from layer2.windows import build


class WindowSqlTest(unittest.TestCase):
    def test_september_right_party_stops_before_the_exam_morning(self):
        sql = build("rpc", None, None, "hour")
        self.assertIn("direction='outbound'", sql)
        self.assertIn("coalesce(channel_v2, channel)='call'", sql)
        self.assertIn("contact_ts_local < TIMESTAMP '2026-09-28'", sql)
        self.assertNotIn("gender", sql.lower())

    def test_cost_drops_system_and_internal_rows(self):
        sql = build("cost", SEP, None, "channel", outbound_only=True)
        self.assertIn("coalesce(system_event_type, '') = ''", sql)
        self.assertIn("direction <> 'internal'", sql)
        self.assertIn("direction = 'outbound'", sql)

    def test_open_book_is_a_null_outcome_and_dpd_is_not_filled_in(self):
        dpd = build("avg_dpd", None, None, "queue")
        self.assertIn("outcome IS NULL", dpd)
        self.assertNotIn("coalesce(current_dpd", dpd.lower())
        opened = build("open_bucket", None, None, "bucket")
        self.assertIn("outcome IS NULL", opened)
        late = build("delinquency", None, None, "product")
        self.assertIn("dpd IS NOT NULL", late)
        self.assertNotIn("coalesce(dpd", late.lower())

    def test_attempts_are_outbound_and_exclude_system_rows(self):
        sql = build("attempts", None, None, "bucket")
        self.assertIn("outcome IS NULL", sql)
        self.assertIn("h.direction = 'outbound'", sql)
        self.assertIn("coalesce(h.system_event_type, '') = ''", sql)

    def test_a_break_rate_leaves_open_and_cancelled_promises_out(self):
        sql = build("broken_site", None, None, "site")
        self.assertIn("'kept'", sql)
        self.assertIn("'partially_kept'", sql)
        self.assertIn("'broken'", sql)
        self.assertNotIn("'open'", sql)
        self.assertNotIn("cancelled", sql)

    def test_a_grouping_outside_the_allowlist_is_not_sql(self):
        self.assertIsNone(build("rpc", None, None, "gender"))
        self.assertIsNone(build("avg_dpd", None, None, "citizenship"))


if __name__ == "__main__":
    unittest.main()
