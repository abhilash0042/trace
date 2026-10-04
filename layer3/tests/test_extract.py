import unittest

from layer3.text_extract import extract_spans


class ExtractTest(unittest.TestCase):
    def test_customer_hardship_and_dispute_keep_offsets(self):
        spans = extract_spans(
            "My hours at work were reduced in Apr. Why was I charged a late fee?",
            source_id="T-1",
            source_kind="transcript",
            speaker="customer",
        )
        kinds = {item["evidence_type"] for item in spans}
        self.assertIn("income_disruption", kinds)
        self.assertIn("dispute", kinds)
        income = next(item for item in spans if item["evidence_type"] == "income_disruption")
        self.assertEqual(income["source_id"], "T-1")
        self.assertLess(income["start"], income["end"])
        self.assertTrue(income["span"])
        self.assertEqual(income["extractor_version"], "allowlist-v1")

    def test_agent_turn_is_not_an_admission(self):
        spans = extract_spans(
            "The customer was laid off and I will stop calling.",
            source_id="T-2",
            source_kind="transcript",
            speaker="agent",
        )
        self.assertEqual({item["evidence_type"] for item in spans}, {"evidence_quality"})

    def test_protected_topic_is_dropped(self):
        spans = extract_spans(
            "Customer reports a disability and hours were cut.",
            source_id="N-1",
            source_kind="note",
            speaker="customer",
        )
        self.assertNotIn("income_disruption", {item["evidence_type"] for item in spans})

    def test_edited_note_can_carry_unknown_time(self):
        spans = extract_spans(
            "spoke w/ cust. pay was cut since Apr.",
            source_id="N-2",
            source_kind="note",
            speaker="customer",
            known_time="unknown",
        )
        income = next(item for item in spans if item["evidence_type"] == "income_disruption")
        self.assertEqual(income["known_time"], "unknown")


if __name__ == "__main__":
    unittest.main()
