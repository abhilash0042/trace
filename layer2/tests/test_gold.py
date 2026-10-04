"""Province aliases and the person-list grain. No customer rows."""

import unittest

from layer2.gold import min_dpd, person_list_sql, province_code, province_expr


class GoldRuleTest(unittest.TestCase):
    def test_province_aliases_collapse_before_a_group(self):
        expr = province_expr("c.province_code")
        for alias in ("Ont.", "B.C.", "Alta.", "Quebec", "PQ", "Man.", "N.S."):
            self.assertIn(f"WHEN '{alias}'", expr)
        self.assertEqual(province_code("customers in Quebec"), "QC")
        self.assertEqual(province_code("the PQ book"), "QC")
        self.assertEqual(province_code("British Columbia"), "BC")
        self.assertEqual(province_code("in Ontario"), "ON")

    def test_bare_on_is_not_ontario(self):
        self.assertIsNone(province_code("customers on a payment plan"))
        self.assertIsNone(province_code("how many people are on the book"))

    def test_a_day_threshold_is_read_from_the_question(self):
        self.assertEqual(min_dpd("at least 60 days past due"), 60)
        self.assertEqual(min_dpd("60+ DPD"), 60)
        self.assertEqual(min_dpd("90 days or more"), 90)
        self.assertIsNone(min_dpd("the open book"))

    def test_the_person_list_is_one_row_per_person(self):
        sql = person_list_sql("QC", 60)
        self.assertIn("GROUP BY 1", sql)
        self.assertIn("k.dpd >= 60", sql)
        self.assertIn("p.status = 'broken'", sql)
        self.assertIn("(k.outcome IS NULL OR k.outcome = '')", sql)
        self.assertIn("WHEN 'PQ' THEN 'QC'", sql)
        self.assertNotIn("past_due", sql)
        with self.assertRaises(ValueError):
            person_list_sql("XX", 60)
        with self.assertRaises(ValueError):
            person_list_sql("QC", -1)


if __name__ == "__main__":
    unittest.main()
