"""Hardship fields. The description does not choose the offer."""

import unittest
from datetime import date

from layer4.eligibility import best_offer, current_version, evaluate
from layer4.tests.test_card import _ctx, _programs


def _facts(**overrides):
    facts = dict(_ctx()["hardship_facts"])
    facts.update(overrides)
    return facts


class EligibilityTest(unittest.TestCase):
    def test_the_latest_covering_version_wins(self):
        current = dict(current_version(_programs(), "HP-LOAN-RED3"))
        newer = dict(current)
        newer["version"] = "2026.2"
        newer["effective_from"] = "2026-06-01"
        self.assertEqual(current_version([current, newer], "HP-LOAN-RED3")["version"], "2026.2")
        self.assertEqual(current_version([newer, current], "HP-LOAN-RED3")["version"], "2026.2")
        self.assertEqual(
            current_version(_programs(), "HP-LOAN-RED3", date(2026, 1, 15))["version"],
            "2025.1",
        )

    def test_each_field_can_refuse_the_offer(self):
        program = current_version(_programs(), "HP-LOAN-RED3")
        cases = [
            ({"dpd": None}, "insufficient_evidence"),
            ({"dpd": 91}, "dpd"),
            ({"product_type": "card"}, "product"),
            ({"months_on_book": 2}, "months_on_book"),
            ({"uses_12m": 1}, "uses"),
            ({"uses_12m": None}, "insufficient_evidence"),
            ({"insolvency": True}, "insolvency"),
            ({"broken_plan_90d": True}, "broken_plan_90d"),
            ({"hardship_level": "none"}, "hardship_level"),
            ({"hardship_level": None, "late_payroll": False}, "insufficient_evidence"),
        ]
        for overrides, reason in cases:
            status, got = evaluate(program, _facts(**overrides))
            self.assertEqual(status, "ineligible", overrides)
            self.assertEqual(got, reason, overrides)

    def test_a_specialist_programme_is_not_the_collector_line(self):
        program = dict(current_version(_programs(), "HP-LOAN-RED3"))
        program["approver_level"] = "specialist"
        status, reason = evaluate(program, _facts())
        self.assertEqual((status, reason), ("needs_specialist_approval", "specialist"))
        self.assertIsNone(best_offer([program], _facts()))

    def test_red3_beats_another_eligible_programme(self):
        other = {
            "program_id": "HP-OTHER",
            "version": "2026.1",
            "product_types": ["personal_loan"],
            "description": "Other",
            "min_hardship_level": "possible",
            "max_dpd": 90,
            "min_months_on_book": 6,
            "max_uses_12m": 1,
            "excludes_insolvency": False,
            "excludes_broken_plan_90d": False,
            "requires_income_evidence": False,
            "payment_reduction_pct": 0.4,
            "duration_months": 2,
            "approver_level": "agent",
            "effective_from": "2026-03-01",
            "effective_to": "9999-12-31",
        }
        chosen = best_offer([other, *_programs()], _facts())
        self.assertEqual(chosen["program_id"], "HP-LOAN-RED3")
        self.assertEqual(chosen["version"], "2026.1")

    def test_a_version_outside_its_interval_is_not_current(self):
        status, reason = evaluate(_programs()[0], _facts())
        self.assertEqual((status, reason), ("ineligible", "outside the version interval"))
        self.assertIsNone(current_version(_programs(), "HP-MISSING"))


if __name__ == "__main__":
    unittest.main()
