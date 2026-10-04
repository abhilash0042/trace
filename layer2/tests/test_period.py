"""Windows named in a question. September stops on the exam day."""

import unittest

from layer2.period import AUG, Q3, SEP, TRAIL, YTD, contact_bounds, is_exam, parse_period, parse_roll


class PeriodTest(unittest.TestCase):
    def test_this_month_stops_on_the_exam_day(self):
        span = parse_period("What changed this month?")
        self.assertEqual(span, SEP)
        self.assertEqual(span.end, "2026-09-28")

    def test_september_does_not_run_past_the_exam_day(self):
        span = parse_period("Show September 2026")
        self.assertEqual(span.start, "2026-09-01")
        self.assertEqual(span.end, "2026-09-28")

    def test_last_month_is_august(self):
        self.assertEqual(parse_period("How did last month look?"), AUG)

    def test_a_closed_month_keeps_its_last_day(self):
        span = parse_period("during August 2026")
        self.assertEqual((span.start, span.end), ("2026-08-01", "2026-08-31"))

    def test_the_third_quarter_stops_on_the_exam_day(self):
        self.assertEqual(parse_period("in the third quarter"), Q3)
        self.assertEqual(parse_period("results for Q3"), Q3)
        self.assertEqual(Q3.end, "2026-09-28")

    def test_a_trailing_year_and_a_calendar_year(self):
        self.assertEqual(parse_period("over the last 12 months"), TRAIL)
        year = parse_period("opened in 2026")
        self.assertEqual(year, YTD)
        self.assertTrue(year.end_open)

    def test_today_is_the_exam_day(self):
        span = parse_period("What is open today?")
        self.assertEqual((span.start, span.end), ("2026-09-28", "2026-09-28"))

    def test_september_contacts_stop_before_the_exam_morning(self):
        self.assertEqual(contact_bounds(SEP), ("2026-09-01", "2026-09-28"))

    def test_august_includes_the_last_day(self):
        self.assertEqual(contact_bounds(AUG), ("2026-08-01", "2026-09-01"))

    def test_a_roll_uses_month_ends(self):
        self.assertEqual(parse_roll("from March 2026 to June 2026"), ("2026-03-31", "2026-06-30"))

    def test_the_exam_window_is_the_one_already_certified(self):
        self.assertTrue(is_exam("rpc", None, None))
        self.assertTrue(is_exam("rpc", SEP, None))
        self.assertFalse(is_exam("rpc", AUG, None))
        self.assertTrue(is_exam("broken_prior", None, None))


if __name__ == "__main__":
    unittest.main()
