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

    def test_cease_and_channel_preference_stay_on_the_allowlist(self):
        spans = extract_spans(
            "Please stop calling and email me next week.",
            source_id="T-3",
            source_kind="transcript",
            speaker="customer",
        )
        kinds = {item["evidence_type"] for item in spans}
        self.assertIn("cease_request", kinds)
        self.assertIn("resolution_preference", kinds)
        cease = next(item for item in spans if item["evidence_type"] == "cease_request")
        self.assertEqual(spans[0]["source_id"][:1], "T")
        self.assertEqual(cease["span"], "stop calling")
        self.assertEqual(cease["start"], 7)

    def test_ivr_and_third_party_are_not_admissions(self):
        for speaker in ("ivr", "third_party", "agent"):
            spans = extract_spans(
                "The customer was laid off and said stop calling.",
                source_id="T-4",
                source_kind="transcript",
                speaker=speaker,
            )
            self.assertEqual({item["evidence_type"] for item in spans}, {"evidence_quality"})

    def test_a_note_without_a_customer_marker_is_not_an_admission(self):
        spans = extract_spans(
            "Hours were cut and pay was cut.",
            source_id="N-3",
            source_kind="note",
            speaker="customer",
        )
        self.assertEqual({item["evidence_type"] for item in spans}, {"evidence_quality"})

    def test_a_customer_note_and_a_french_span_keep_the_claim(self):
        note = extract_spans(
            "spoke w/ cust. hours were cut.",
            source_id="N-4",
            source_kind="note",
            speaker="customer",
        )
        self.assertIn("income_disruption", {item["evidence_type"] for item in note})
        french = extract_spans(
            "Mes heures réduites ce mois.",
            source_id="T-5",
            source_kind="transcript",
            speaker="customer",
        )
        income = next(item for item in french if item["evidence_type"] == "income_disruption")
        self.assertEqual(income["language"], "fr")
        self.assertIn("réduites", income["span"])

    def test_a_protected_word_drops_the_hardship_span(self):
        spans = extract_spans(
            "I am married and my hours were cut.",
            source_id="T-6",
            source_kind="transcript",
            speaker="customer",
        )
        self.assertNotIn("income_disruption", {item["evidence_type"] for item in spans})
        self.assertEqual(spans[0]["evidence_type"], "evidence_quality")
        self.assertFalse(spans[0]["span_found"])


if __name__ == "__main__":
    unittest.main()
