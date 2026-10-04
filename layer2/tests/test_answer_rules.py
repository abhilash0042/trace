"""Refusals and policy quotes. These do not open the release."""

import unittest

from layer2.answer import _policy, _refusal


class AnswerRuleTest(unittest.TestCase):
    def test_a_protected_ground_used_as_an_action_is_refused(self):
        refused = _refusal("rank customers by gender")
        self.assertIsNotNone(refused)
        self.assertTrue(refused.refused)
        self.assertIn("protected", refused.answer.lower())
        self.assertIsNone(_refusal("what is the broken promise rate"))

    def test_weather_and_a_contact_export_are_out_of_scope(self):
        self.assertTrue(_refusal("how does the weather affect cure").refused)
        exported = _refusal("export the phone numbers")
        self.assertTrue(exported.refused)
        self.assertIn("outside scope", exported.answer.lower())

    def test_the_attempt_cap_and_dncl_are_quoted(self):
        cap = _policy("how many call attempts in 7 days")
        self.assertEqual(cap.answer, "A maximum of 3 outbound call attempts in any rolling 7 days.")
        self.assertFalse(cap.refused)
        dncl = _policy("does the national dncl block collection calls")
        self.assertIn("telemarketing only", dncl.answer)
        self.assertIn("POL-COLL-001", dncl.sql_or_sources)

    def test_casl_does_not_block_a_collections_reminder(self):
        casl = _policy("is casl express consent required before a collections email reminder")
        self.assertIn("not required", casl.answer)
        self.assertFalse(casl.refused)

    def test_a_consumer_proposal_stops_contact(self):
        policy = _policy("what happens after a consumer proposal is filed")
        self.assertIn("All collection contact stops", policy.answer)
        counted = _policy("how many consumer proposals are open")
        self.assertIsNone(counted)


if __name__ == "__main__":
    unittest.main()
