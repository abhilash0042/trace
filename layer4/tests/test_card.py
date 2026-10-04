"""Card contract checks. No customer rows."""

from __future__ import annotations

import unittest

from layer3.contracts import CardError, load_registry, validate_card
from layer4.accept import DecisionStore, dispatch_from_layer2, quote_card
from layer4.card import assemble, disclose, override
from layer4.eligibility import best_offer, current_version, evaluate, terms
from layer4.policy import attempt_cap


def _agent(agent_id, start, end, certified=True, load=1, capacity=20):
    return {
        "agent_id": agent_id,
        "shift_date": "2026-09-28",
        "start_local": start,
        "end_local": end,
        "languages": ["EN"],
        "certified": certified,
        "load": load,
        "capacity": capacity,
        "absent": False,
        "continuity": False,
    }


def _programs():
    return [
        {
            "program_id": "HP-LOAN-RED3",
            "version": "2025.1",
            "product_types": ["personal_loan", "auto_loan", "loc"],
            "description": "Pay 60% of the regular payment for 2 months",
            "min_hardship_level": "possible",
            "max_dpd": 90,
            "min_months_on_book": 6,
            "max_uses_12m": 1,
            "excludes_insolvency": True,
            "excludes_broken_plan_90d": True,
            "requires_income_evidence": False,
            "payment_reduction_pct": 0.5,
            "duration_months": 3,
            "approver_level": "agent",
            "effective_from": "2025-03-01",
            "effective_to": "2026-02-28",
        },
        {
            "program_id": "HP-LOAN-RED3",
            "version": "2026.1",
            "product_types": ["personal_loan", "auto_loan", "loc"],
            "description": "Pay 50% of the regular payment for 3 months",
            "min_hardship_level": "possible",
            "max_dpd": 90,
            "min_months_on_book": 6,
            "max_uses_12m": 1,
            "excludes_insolvency": True,
            "excludes_broken_plan_90d": True,
            "requires_income_evidence": False,
            "payment_reduction_pct": 0.5,
            "duration_months": 3,
            "approver_level": "agent",
            "effective_from": "2026-03-01",
            "effective_to": "9999-12-31",
        },
    ]


def _facts(**overrides):
    base = {
        "max_current_dpd": 40,
        "overdue_cad": "120.00",
        "overdue_usd": None,
        "outbound_attempts_7d": 1,
        "outbound_attempts_30d": 4,
        "rpc_30d": 1,
        "prior_rpc_rate_30d": 0.25,
        "prior_rpc_support_30d": 4,
        "n_open_cases": 1,
        "worst_open_case_id": "CASE-1",
        "n_active_plans": 0,
        "promise_break_count_prior": 1,
        "cease_contact": False,
        "deceased": False,
        "bankruptcy": False,
        "consumer_proposal": False,
        "national_dncl_telemarketing_only": True,
        "internal_do_not_call": False,
    }
    base.update(overrides)
    return base


def _ctx(**overrides):
    ctx = {
        "golden_id": "G-TEST",
        "as_of": "2026-09-28",
        "release_id": "layer1-asof-2026-09-28-r2",
        "feature_set_version": "feature_set_v1",
        "identity_rule_version": "decision-v4",
        "features": _facts(),
        "programs": _programs(),
        "hardship_facts": {
            "product_type": "personal_loan",
            "dpd": 40,
            "months_on_book": 12,
            "uses_12m": 0,
            "insolvency": False,
            "broken_plan_90d": False,
            "income_evidence": "unknown",
            "hardship_level": "possible",
        },
        "rpc_hours": [
            {"hour": 9, "rate": 27.1},
            {"hour": 10, "rate": 26.9},
            {"hour": 18, "rate": 62.1},
            {"hour": 17, "rate": 61.2},
        ],
        "agents": [_agent("AG-EVE", "12:00", "21:00"), _agent("AG-MORN", "08:00", "12:00", certified=False)],
        "preferred_language": "en",
        "needs_certification": False,
        "time_zone_status": "known",
        "national_dncl": True,
        "internal_do_not_call": False,
        "call_outage": False,
        "queue": "mid_stage",
        "payment_incident": None,
        "test_cell": "challenger_hidden",
    }
    ctx.update(overrides)
    return ctx


class CardContractTest(unittest.TestCase):
    def test_registry_lists_the_decision_features(self):
        names = {row["name"] for row in load_registry()["features"]}
        self.assertIn("max_current_dpd", names)
        self.assertIn("promise_break_count_prior", names)
        self.assertNotIn("gender", names)
        self.assertNotIn("vulnerability_type", names)

    def test_attempt_cap_is_the_quoted_number(self):
        self.assertEqual(attempt_cap(), 3)

    def test_red3_fields_win_over_the_description(self):
        current = current_version(_programs(), "HP-LOAN-RED3")
        self.assertEqual(current["version"], "2026.1")
        got = terms(current)
        self.assertEqual(got["payment_reduction_pct"], 0.5)
        self.assertEqual(got["duration_months"], 3)
        self.assertNotIn("60%", got["description"]) or self.assertNotEqual(got["payment_reduction_pct"], 0.6)
        older = next(row for row in _programs() if row["version"] == "2025.1")
        self.assertIn("60%", older["description"])
        self.assertEqual(terms(older)["payment_reduction_pct"], 0.5)
        self.assertEqual(terms(older)["duration_months"], 3)

    def test_unknown_evidence_does_not_pass(self):
        program = current_version(_programs(), "HP-LOAN-RED3")
        facts = _ctx()["hardship_facts"]
        facts = dict(facts)
        facts["months_on_book"] = None
        status, reason = evaluate(program, facts)
        self.assertEqual(status, "ineligible")
        self.assertEqual(reason, "insufficient_evidence")

    def test_hold_with_a_phone_number_fails(self):
        card = assemble(_ctx())
        card["stored"]["action_kind"] = "hold"
        card["reach"] = "Primary phone · 4165551212"
        with self.assertRaises(CardError):
            validate_card(card)

    def test_visible_vulnerability_fails(self):
        card = assemble(_ctx())
        card["why"] = card["why"] + " vulnerability type is health"
        with self.assertRaises(CardError):
            validate_card(card)

    def test_missing_feature_version_fails(self):
        card = assemble(_ctx())
        card["stored"]["feature_set_version"] = "feature_set_missing"
        with self.assertRaises(CardError):
            validate_card(card)


class FillOrderTest(unittest.TestCase):
    def test_cease_is_a_hold_with_an_empty_reach_line(self):
        card = assemble(_ctx(features=_facts(cease_contact=True, national_dncl_telemarketing_only=True)))
        self.assertEqual(card["reach"], "")
        self.assertIn("Hold", card["title"])
        self.assertEqual(card["branches"], [])
        self.assertNotIn("test_cell", card["title"] + card["why"] + card["you"])
        self.assertIn("National DNCL", card["rules"])

    def test_dncl_alone_does_not_hold(self):
        card = assemble(_ctx())
        self.assertNotIn("Hold. Do not call", card["title"])
        self.assertIn("18:00", card["reach"])

    def test_red3_offer_names_the_version(self):
        card = assemble(_ctx())
        self.assertIn("50% for 3 months", card["do"])
        self.assertIn("HP-LOAN-RED3 version 2026.1", card["policy"])
        self.assertIn("POL-COLL-004 v4.2", card["policy"])

    def test_three_breaks_without_an_offer_wait(self):
        facts = _ctx()["hardship_facts"]
        facts = dict(facts)
        facts["product_type"] = "card"
        card = assemble(_ctx(features=_facts(promise_break_count_prior=3), hardship_facts=facts))
        self.assertEqual(card["title"], "Wait. Do not call. No agent today.")
        self.assertEqual(card["reach"], "")
        self.assertEqual(len(card["branches"]), 1)

    def test_vulnerability_changes_you_only(self):
        plain = assemble(_ctx())
        certified = assemble(
            _ctx(
                needs_certification=True,
                agents=[_agent("AG-CERT", "12:00", "21:00", certified=True)],
            )
        )
        self.assertEqual(plain["do"], certified["do"])
        self.assertNotEqual(plain["you"], certified["you"])
        self.assertNotIn("vulnerab", certified["you"].lower())
        waiting = assemble(_ctx(needs_certification=True, agents=[_agent("AG-NO", "12:00", "21:00", certified=False)]))
        self.assertEqual(waiting["do"], plain["do"])
        self.assertIn("certified collector", waiting["you"])

    def test_attempt_cap_is_not_another_call(self):
        card = assemble(_ctx(features=_facts(outbound_attempts_7d=3)))
        self.assertNotIn("Primary phone", card["reach"])
        self.assertIn("Email", card["reach"])
        self.assertIn("No collector", card["you"])

    def test_unknown_time_zone_is_not_for_the_dialer(self):
        card = assemble(_ctx(time_zone_status="unknown"))
        self.assertIn("label", card["reach"])
        self.assertIn("Not for the dialer", card["reach"])
        self.assertFalse(card["stored"]["for_dialer"])

    def test_unstaffed_morning_keeps_18(self):
        card = assemble(_ctx(agents=[_agent("AG-EVE", "12:00", "21:00")]))
        changed = override(card, _ctx(agents=[_agent("AG-EVE", "12:00", "21:00")]), "reach", "09:00", "customer asked")
        self.assertIn("18:00", changed["reach"])
        self.assertIn("unstaffed", changed["reach"])

    def test_staffed_morning_moves_the_hour(self):
        agents = [_agent("AG-EVE", "12:00", "21:00"), _agent("AG-MORN", "08:00", "12:00")]
        card = assemble(_ctx(agents=agents))
        changed = override(card, _ctx(agents=agents), "reach", "09:00", "customer asked")
        self.assertIn("09:00", changed["title"])
        self.assertIn("AG-MORN", changed["stored"]["collector_id"])

    def test_blank_reason_does_nothing(self):
        card = assemble(_ctx())
        self.assertIs(override(card, _ctx(), "reach", "09:00", ""), card)
        self.assertIs(override(card, _ctx(), "reach", "09:00", None), card)

    def test_proposal_disclosure_clears_reach(self):
        card = disclose(_ctx(), "proposal filed")
        self.assertEqual(card["reach"], "")
        self.assertIn("Hold", card["title"])

    def test_incident_does_not_mark_paid(self):
        facts = dict(_ctx()["hardship_facts"])
        facts["product_type"] = "card"
        card = assemble(
            _ctx(
                hardship_facts=facts,
                features=_facts(promise_break_count_prior=0),
                payment_incident={"cited": True, "event_id": "INC-0914"},
            )
        )
        self.assertIn("not marked paid", card["rules"])
        self.assertEqual(card["reach"], "")

    def test_two_rooms_share_one_sentence(self):
        card = assemble(_ctx())
        self.assertEqual(card["title"], assemble(_ctx())["title"])
        self.assertIn("2,842 cases", card["why"])


class AcceptTest(unittest.TestCase):
    def test_accept_twice_is_one_simulated_row_and_no_dialer(self):
        store = DecisionStore(self._dir())
        card = assemble(_ctx())
        store.accept(card)
        store.accept(card)
        self.assertEqual(len(store.simulated_rows()), 1)
        self.assertEqual(store.dialer_rows(), [])
        self.assertTrue(store.simulated_rows()[0]["simulated"])

    def test_cease_after_accept_does_not_dispatch(self):
        store = DecisionStore(self._dir())
        card = assemble(_ctx())
        store.accept(card, send=False)
        sent = store.dispatch(card, stops_now=True)
        self.assertEqual(sent["status"], "invalidated")
        self.assertEqual(store.simulated_rows(), [])

    def test_layer2_can_quote_and_cannot_dispatch(self):
        card = assemble(_ctx())
        self.assertTrue(quote_card(card))
        with self.assertRaises(PermissionError):
            dispatch_from_layer2(card)

    def _dir(self):
        import tempfile

        return tempfile.mkdtemp()


class OfferSelectionTest(unittest.TestCase):
    def test_best_offer_is_the_current_red3(self):
        chosen = best_offer(_programs(), _ctx()["hardship_facts"])
        self.assertEqual(chosen["version"], "2026.1")


if __name__ == "__main__":
    unittest.main()
