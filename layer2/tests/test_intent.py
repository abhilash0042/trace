"""A question lands on one certified route, or on a refusal to guess."""

import unittest

from layer2.intent import read_question


class IntentTest(unittest.TestCase):
    def test_a_site_break_rate_is_not_the_prior_break_table(self):
        reading = read_question("What is the broken promise rate by agent site?")
        self.assertEqual(reading.route, "broken_site")
        self.assertEqual(reading.group, "site")

    def test_already_broken_wins_over_the_general_break_rate(self):
        reading = read_question("How often do customers who already broke a promise break the next one?")
        self.assertEqual(reading.route, "broken_prior")
        self.assertEqual(reading.group, "prior")

    def test_right_party_by_hour_stays_on_the_call_rate(self):
        reading = read_question("What is the right-party contact rate by local hour?")
        self.assertEqual(reading.route, "rpc")
        self.assertEqual(reading.group, "hour")

    def test_cost_per_right_party_is_not_cost_per_contact(self):
        reading = read_question("What is the cost per right-party contact by channel?")
        self.assertEqual(reading.route, "cost_rpc")
        self.assertEqual(reading.group, "channel")

    def test_a_tied_question_is_not_guessed(self):
        reading = read_question("What is the expensive hardship rate?")
        self.assertEqual(reading.route, "")
        self.assertEqual(set(reading.ambiguous), {"hardship", "cost"})

    def test_a_person_list_needs_a_province_a_threshold_and_a_break(self):
        reading = read_question(
            "Which customers in Quebec have a broken promise and are 60 days or more past due?"
        )
        self.assertEqual(reading.route, "person_list")

    def test_bare_on_is_not_a_province_list(self):
        reading = read_question("Which customers on a plan broke a promise at 60 days or more?")
        self.assertNotEqual(reading.route, "person_list")

    def test_the_dialer_outage_is_its_own_route(self):
        reading = read_question("What happened in the dialer outage?")
        self.assertEqual(reading.route, "dialer")

    def test_a_supplied_metric_still_uses_the_narrower_wording(self):
        reading = read_question(
            "broken promise rate for people who previously broken a promise",
            metric_id="broken_promise_rate",
        )
        self.assertEqual(reading.route, "broken_prior")
        kept = read_question("promise kept rate for the challenger", metric_id="promise_kept_rate")
        self.assertEqual(kept.route, "kept_cell")
        cure = read_question("cure rate for vulnerable customers", metric_id="cure_rate")
        self.assertEqual(cure.route, "cure_pilot")


if __name__ == "__main__":
    unittest.main()
