"""The gate, then the action. A later slot cannot put a call back."""

import unittest

from layer4.accept import DecisionStore
from layer4.card import apply_outcome, assemble, override, plate_fields
from layer4.tests.test_card import _agent, _ctx, _facts


def _scores(hour_p=0.9):
    return [
        {
            "hour": hour,
            "p": hour_p,
            "calls_30d": 4,
            "rpc_30d": 3,
            "calls_hour_90d": 2,
            "rpc_hour_90d": 2,
            "calls_90d": 4,
            "book_hour_dow_rate": 0.4,
        }
        for hour in range(9, 21)
    ]


class GateTest(unittest.TestCase):
    def test_each_stop_is_a_hold_and_a_null_stop_is_not(self):
        for flag in ("cease_contact", "deceased", "bankruptcy", "consumer_proposal"):
            card = assemble(_ctx(features=_facts(**{flag: True}), reach_scores=_scores()))
            self.assertEqual(card["stored"]["action_kind"], "hold", flag)
            self.assertEqual(card["reach"], "", flag)
            self.assertEqual(card["branches"], [], flag)
            self.assertNotIn("Primary phone", card["title"] + card["you"])
        clear = assemble(_ctx(features=_facts(cease_contact=None, deceased=None, bankruptcy=None, consumer_proposal=None)))
        self.assertNotEqual(clear["stored"]["action_kind"], "hold")
        self.assertIn("Primary phone", clear["reach"])

    def test_a_wait_and_an_incident_ignore_a_high_reach_score(self):
        facts = dict(_ctx()["hardship_facts"])
        facts["product_type"] = "card"
        waiting = assemble(
            _ctx(
                features=_facts(promise_break_count_prior=3),
                hardship_facts=facts,
                reach_scores=_scores(),
            )
        )
        self.assertEqual(waiting["title"], "Wait. Do not call. No agent today.")
        self.assertEqual(waiting["reach"], "")
        self.assertFalse(waiting["stored"]["for_dialer"])
        incident = assemble(
            _ctx(
                hardship_facts=facts,
                features=_facts(promise_break_count_prior=0),
                payment_incident={"cited": True, "event_id": "INC-0914"},
                reach_scores=_scores(),
            )
        )
        self.assertEqual(incident["reach"], "")
        self.assertIn("not marked paid", incident["rules"])

    def test_do_not_call_and_an_outage_are_not_another_call(self):
        for ctx in (
            _ctx(internal_do_not_call=True),
            _ctx(call_outage=True),
            _ctx(features=_facts(outbound_attempts_7d=None)),
        ):
            card = assemble(ctx)
            self.assertNotEqual(card["stored"]["action_kind"], "call")
            self.assertNotIn("Primary phone", card["reach"])
            self.assertIn("No collector", card["you"])

    def test_the_card_is_not_for_the_dialer_and_keeps_the_currencies_apart(self):
        card = assemble(
            _ctx(features=_facts(overdue_cad="10.00", overdue_usd="3.00", max_current_dpd=None))
        )
        self.assertFalse(card["stored"]["for_dialer"])
        self.assertIn("Not for the dialer", card["reach"])
        self.assertIn("10.00 CAD", card["why"])
        self.assertIn("3.00 USD", card["why"])
        self.assertNotIn("13", card["why"])
        self.assertNotIn("Open days past due", card["why"])
        shown = plate_fields(card)
        self.assertNotIn("test_cell", shown)

    def test_language_capacity_absence_and_the_shift_date_leave_the_action(self):
        plain = assemble(_ctx())
        french = assemble(_ctx(preferred_language="fr"))
        full = assemble(_ctx(agents=[_agent("AG-FULL", "12:00", "21:00", load=20, capacity=20)]))
        absent = assemble(_ctx(agents=[_agent("AG-OUT", "12:00", "21:00") | {"absent": True}]))
        other_day = assemble(
            _ctx(agents=[_agent("AG-YDAY", "12:00", "21:00") | {"shift_date": "2026-09-27"}])
        )
        for card in (french, full, absent, other_day):
            self.assertEqual(card["do"], plain["do"])
            self.assertIsNone(card["stored"]["collector_id"])
            self.assertIn("18:00", card["reach"])

    def test_an_override_cannot_undo_the_gate_or_skip_a_reason(self):
        card = assemble(_ctx())
        held = override(card, _ctx(), "do", "hold the file", "customer filed")
        self.assertEqual(held["reach"], "")
        self.assertIn("Hold", held["title"])
        kept = override(card, _ctx(), "do", "demand the full amount", "they can pay")
        self.assertIn("50% for 3 months", kept["do"])
        self.assertIn("did not allow", kept["rules"])
        uncertified = _ctx(
            needs_certification=True,
            agents=[_agent("AG-NO", "12:00", "21:00", certified=False)],
        )
        waiting = assemble(uncertified)
        refused = override(waiting, uncertified, "you", "AG-NO", "transfer")
        self.assertIn("certification", refused["rules"])
        self.assertNotIn("Transfer to AG-NO", refused["you"])

    def test_the_proposal_branch_has_an_empty_reach_line(self):
        card = assemble(_ctx())
        branch = next(item for item in card["branches"] if "proposal" in item["if"])
        self.assertEqual(branch["reach"], "")
        self.assertIn("Hold", branch["title"])
        nxt = apply_outcome(_ctx(features=_facts(bankruptcy=False)), "bankruptcy")
        self.assertEqual(nxt["stored"]["rebuilt_from"], "gate")
        self.assertEqual(nxt["reach"], "")

    def test_accepting_a_hold_does_not_simulate_a_dispatch(self):
        import tempfile

        store = DecisionStore(tempfile.mkdtemp())
        card = assemble(_ctx(features=_facts(deceased=True)))
        sent = store.accept(card)
        self.assertEqual(sent["status"], "invalidated")
        self.assertEqual(store.simulated_rows(), [])
        self.assertEqual(store.dialer_rows(), [])
        card = assemble(_ctx())
        card["stored"]["for_dialer"] = True
        with self.assertRaises(RuntimeError):
            store.dispatch(card)

    def test_a_message_channel_is_named_on_the_you_line(self):
        import layer4.value as value

        saved = dict(value._cache)
        value._cache["best"] = "sms"
        try:
            quiet = assemble(_ctx(features=_facts(outbound_attempts_7d=3)))
            self.assertIn("SMS", quiet["reach"])
            self.assertIn("SMS", quiet["you"])
            self.assertNotIn("Email does not", quiet["you"])
            calling = assemble(_ctx(features=_facts(outbound_attempts_7d=2)))
            branch = next(item for item in calling["branches"] if "last attempt" in item["if"])
            self.assertIn("sms", branch["title"])
            self.assertIn("SMS", branch["you"])
        finally:
            value._cache.clear()
            value._cache.update(saved)


if __name__ == "__main__":
    unittest.main()
