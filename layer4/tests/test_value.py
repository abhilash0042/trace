"""Channel value is an association measured before September."""

import unittest

import duckdb

from layer4.value import check_september, measure


class ValueTest(unittest.TestCase):
    def setUp(self):
        self.con = duckdb.connect()
        self.con.execute(
            """
            CREATE TABLE contacts (
              direction VARCHAR,
              channel VARCHAR,
              channel_v2 VARCHAR,
              payment_amount DOUBLE,
              payment_taken_flag BOOLEAN,
              link_payment_flag BOOLEAN,
              app_payment_after_contact_flag BOOLEAN,
              contact_cost_cad DOUBLE,
              contact_ts_local TIMESTAMP
            )
            """
        )
        self.con.execute(
            """
            INSERT INTO contacts VALUES
              ('outbound', 'call', 'call', 100, TRUE, FALSE, FALSE, 2.0, TIMESTAMP '2026-07-01'),
              ('outbound', 'call', 'call', NULL, FALSE, FALSE, FALSE, 2.0, TIMESTAMP '2026-07-02'),
              ('inbound', 'call', 'call', 900, TRUE, FALSE, FALSE, 2.0, TIMESTAMP '2026-07-03'),
              ('outbound', 'email', 'email', NULL, TRUE, FALSE, FALSE, 0.01, TIMESTAMP '2026-07-04'),
              ('outbound', 'sms', 'sms', NULL, FALSE, FALSE, FALSE, 0.05, TIMESTAMP '2026-08-01'),
              ('outbound', 'email', 'email', NULL, TRUE, FALSE, FALSE, 0.01, TIMESTAMP '2026-09-10')
            """
        )

    def test_the_message_with_the_higher_value_wins_and_september_is_held_out(self):
        measured = measure(self.con, "contacts")
        self.assertEqual(measured["best_channel"], "email")
        self.assertEqual(measured["channels"]["email"]["contacts"], 1)
        self.assertEqual(measured["channels"]["call"]["contacts"], 2)
        self.assertGreater(
            measured["channels"]["email"]["expected_value_cad"],
            measured["channels"]["call"]["expected_value_cad"],
        )
        self.assertIn("not randomly assigned", measured["assignment"])
        september = check_september(self.con, "contacts")
        self.assertEqual(set(september), {"email"})
        self.assertEqual(september["email"]["contacts"], 1)
        self.assertNotIn("call", september)

    def tearDown(self):
        self.con.close()


if __name__ == "__main__":
    unittest.main()
