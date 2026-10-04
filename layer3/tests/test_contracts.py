"""The card contract and the feature registry refuse a bad plate."""

import unittest

from layer3.contracts import CardError, load_registry, validate_card
from layer3.definitions import feature_select, prior_break_predicate
from layer4.card import assemble
from layer4.load import workable_file_sql
from layer4.tests.test_card import _ctx


class ContractTest(unittest.TestCase):
    def test_the_registry_keeps_protected_attributes_out(self):
        registry = load_registry()
        names = {row["name"] for row in registry["features"]}
        protected = {
            "gender",
            "marital_status",
            "citizenship",
            "household_size",
            "dependants_count",
            "newcomer_program_flag",
            "accessibility_needs_flag",
            "vulnerability_flag",
            "vulnerability_type",
        }
        self.assertFalse(names & protected)
        self.assertTrue(all(row["ranker_may_override"] is False for row in registry["features"]))
        self.assertEqual(len(names), len(registry["features"]))

    def test_a_score_a_protected_word_or_the_test_cell_cannot_be_seen(self):
        card = assemble(_ctx())
        self.assertEqual(card["stored"]["test_cell"], "challenger_hidden")
        visible = " ".join(
            [
                card["title"],
                card["do"],
                card["reach"],
                card["you"],
                card["why"],
                card["rules"],
                card["policy"],
            ]
        ).lower()
        for token in ("challenger", "test_cell", "gender", "vulnerability", "priority_score"):
            self.assertNotIn(token, visible)
        for leaked in ("priority_score 0.82", "gender female", "experiment arm"):
            bad = dict(card)
            bad["why"] = card["why"] + " " + leaked
            with self.assertRaises(CardError):
                validate_card(bad)

    def test_a_hold_with_branches_and_a_digital_collector_are_refused(self):
        card = assemble(_ctx())
        held = dict(card)
        held["stored"] = dict(card["stored"])
        held["stored"]["action_kind"] = "hold"
        held["reach"] = ""
        held["branches"] = [{"if": "They call", "reach": ""}]
        with self.assertRaises(CardError):
            validate_card(held)
        digital = dict(card)
        digital["stored"] = dict(card["stored"])
        digital["stored"]["action_kind"] = "email"
        digital["you"] = "Stay on the file."
        with self.assertRaises(CardError):
            validate_card(digital)

    def test_the_feature_sql_keeps_nulls_and_has_no_protected_name(self):
        sql = feature_select("2026-09-28", None).lower()
        for name in ("gender", "marital", "citizenship", "household", "dependant", "vulnerability"):
            self.assertNotIn(name, sql)
        self.assertIn("max_dpd_primary_open as max_current_dpd", sql)
        self.assertNotIn("coalesce(c.max_dpd_primary_open, 0)", sql)
        self.assertIn("then null", sql)
        self.assertIn("'not_applicable'", sql)
        with self.assertRaises(ValueError):
            prior_break_predicate("p; drop", "2026-09-28")
        with self.assertRaises(ValueError):
            prior_break_predicate("p", "09/28/2026")
        escaped = prior_break_predicate("p", "2026-09-28", "PTP' OR '1'='1")
        self.assertIn("PTP'' OR ''1''=''1", escaped)
        self.assertNotIn("PTP' OR '1'='1", escaped)

    def test_a_null_stop_is_not_a_workable_file(self):
        sql = workable_file_sql()
        for flag in ("cease_contact", "deceased", "bankruptcy", "consumer_proposal"):
            self.assertIn(f"c.{flag} IS NOT TRUE", sql)
        self.assertIn("BETWEEN 1 AND 2", sql)
        self.assertIn("time_zone_status = 'known'", sql)
        self.assertIn("identity_status = 'crm_anchored'", sql)


if __name__ == "__main__":
    unittest.main()
