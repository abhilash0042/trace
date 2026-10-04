"""The sentences a collector would read. Exact text, not just a keyword."""

import unittest

from layer4.card import apply_outcome, assemble, override
from layer4.tests.test_card import _ctx, _facts


def _card_product():
    facts = dict(_ctx()["hardship_facts"])
    facts["product_type"] = "card"
    return facts


class ResultTest(unittest.TestCase):
    def test_the_offer_call_is_one_sentence(self):
        card = assemble(_ctx())
        self.assertEqual(
            card["title"],
            "Offer the 3-month plan, then call the primary phone at 18:00. This file is yours.",
        )
        self.assertEqual(
            card["do"],
            "Offer HP-LOAN-RED3, 50% for 3 months, before asking for the full amount.",
        )
        self.assertEqual(
            card["reach"],
            "Primary phone · 18:00 local · attempt 2 of 3. Not for the dialer.",
        )
        self.assertEqual(
            card["you"],
            "You are on this shift and can offer the plan. Stay on the file.",
        )
        self.assertEqual(card["policy"], "POL-COLL-004 v4.2 and HP-LOAN-RED3 version 2026.1")
        self.assertNotIn("62.1", card["title"] + card["why"] + card["reach"])
        self.assertNotIn("challenger", card["title"] + card["why"] + card["you"])

    def test_a_stop_a_wait_and_the_cap_change_the_sentence(self):
        held = assemble(_ctx(features=_facts(consumer_proposal=True)))
        self.assertEqual(held["title"], "Hold. Do not call. Leave the file.")
        self.assertEqual(held["reach"], "")
        self.assertEqual(held["you"], "Insolvency queue. Nobody calls this file.")

        waiting = assemble(_ctx(features=_facts(promise_break_count_prior=3), hardship_facts=_card_product()))
        self.assertEqual(waiting["title"], "Wait. Do not call. No agent today.")
        self.assertEqual(waiting["you"], "No agent today.")
        self.assertEqual(waiting["branches"][0]["reach"], "")

        capped = assemble(_ctx(features=_facts(outbound_attempts_7d=3)))
        self.assertEqual(capped["title"], "Offer the 3-month plan, then send the reminder by email.")
        self.assertEqual(capped["reach"], "Email on file · attempts 3 of 3 · not a call. Not for the dialer.")
        self.assertEqual(capped["you"], "No collector. Email does not need an agent.")

    def test_no_answer_then_a_proposal_then_a_blank_override(self):
        ctx = _ctx(
            rpc_hours=[
                {"hour": 9, "rate": 27.1},
                {"hour": 18, "rate": 62.1},
                {"hour": 20, "rate": 53.0},
            ]
        )
        first = assemble(ctx)
        nxt = apply_outcome(ctx, "no answer")
        self.assertEqual(
            nxt["title"],
            "Offer the 3-month plan, then call the primary phone at 20:00. This file is yours.",
        )
        self.assertEqual(nxt["reach"], "Primary phone · 20:00 local · attempt 3 of 3. Not for the dialer.")
        self.assertEqual(nxt["do"], first["do"])

        stopped = apply_outcome(ctx, "proposal filed")
        self.assertEqual(stopped["title"], "Hold. Do not call. Leave the file.")
        self.assertEqual(stopped["reach"], "")

        blank = override(first, ctx, "reach", "09:00", "  ")
        self.assertEqual(blank["title"], first["title"])
        self.assertEqual(blank["reach"], first["reach"])


if __name__ == "__main__":
    unittest.main()
