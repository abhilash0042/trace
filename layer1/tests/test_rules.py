import duckdb

from layer1.identity.allocation import golden_id
from layer1.normalize import (
    channel_clean,
    map_province,
    null_class,
    parse_account_ids,
    parse_month_end,
    phone10,
    postal_code,
)
from layer1.transforms import (
    build_c360,
    observed_crm_on_or_before,
    repair_case_customers,
    repair_contact_cases,
    repair_snapshot_ids,
)


def test_leading_zero_and_na_and_phone_mask():
    assert phone10("0003647280") == "0003647280"
    assert phone10("+1 (450) 670 3480") == "4506703480"
    assert phone10("819364xxx00") is None
    assert null_class("NA") == "categorical_na"
    assert null_class("") == "blank"
    assert map_province("Ont.") == "ON"
    assert map_province("") is None
    assert postal_code("n9a4j2") == ("N9A 4J2", "ok")
    assert parse_month_end("03/31/2024") == "2024-03-31"
    assert parse_month_end("31/03/2024") == "2024-03-31"
    assert parse_month_end("20240331") == "2024-03-31"
    assert parse_account_ids('["L-3816800"]') == ["L-3816800"]
    assert parse_account_ids("C-571580") == ["C-571580"]
    assert parse_account_ids("L-3434800;L-3611060") == ["L-3434800", "L-3611060"]
    assert channel_clean(None, "sms", True) == ("sms", "channel_v2")


def test_golden_id_is_stable_and_hides_profile():
    first = golden_id("salt-a", "CRM:KEH-8490")
    assert first == golden_id("salt-a", "CRM:KEH-8490")
    assert first != golden_id("salt-b", "CRM:KEH-8490")
    assert first.startswith("G-")
    assert "KEH" not in first


def _seed(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA silver")
    con.execute("CREATE TABLE silver.customers (crm_customer_id VARCHAR)")
    con.execute("INSERT INTO silver.customers VALUES ('KEH-8490'), ('MAB-1000'), ('AAA-0001'), ('AAA-0002')")
    con.execute(
        """
        CREATE TABLE silver.account_monthly_snapshot (
          account_id VARCHAR, crm_customer_id VARCHAR, evidence_date DATE
        )
        """
    )
    con.execute(
        """
        INSERT INTO silver.account_monthly_snapshot VALUES
          ('C-1', 'KEH-8490', DATE '2024-03-31'),
          ('C-1', 'KEH-8490', DATE '2024-06-30'),
          ('C-1', 'KEH-8493', DATE '2024-09-30'),
          ('C-2', 'ZZZ-0001', DATE '2024-03-31'),
          ('C-2', 'ZZZ-0002', DATE '2024-03-31'),
          ('C-2', 'KEH-8499', DATE '2024-06-30'),
          ('C-3', 'AAA-0001', DATE '2024-03-31'),
          ('C-3', 'AAA-0002', DATE '2024-06-30'),
          ('C-3', 'AAA-0000', DATE '2024-09-30')
        """
    )
    con.execute(
        """
        CREATE TABLE silver.collections_cases (
          case_id VARCHAR, coll_customer_ref VARCHAR, case_open_date DATE
        )
        """
    )
    con.execute(
        """
        INSERT INTO silver.collections_cases VALUES
          ('CS-2025-168538', 'KEH-8490', DATE '2024-01-15'),
          ('CS-2024-000001', 'KEH-8493', DATE '2024-08-01')
        """
    )
    con.execute("CREATE TABLE silver.case_account AS SELECT case_id, coll_customer_ref, case_open_date, 'C-1' AS account_id FROM silver.collections_cases WHERE case_id = 'CS-2024-000001'")
    con.execute(
        """
        CREATE TABLE silver.contact_history (
          contact_id VARCHAR, case_id VARCHAR, crm_customer_id VARCHAR, event_date DATE
        )
        """
    )
    con.execute(
        """
        INSERT INTO silver.contact_history VALUES
          ('CT-1', 'CS-2025-768538X', 'KEH-8490', DATE '2025-02-01'),
          ('CT-2', 'CS-2025-768538X', 'MAB-1000', DATE '2025-02-01')
        """
    )


def test_snapshot_case_and_contact_repairs():
    con = duckdb.connect()
    _seed(con)
    repair_snapshot_ids(con)
    rows = con.execute("SELECT raw_id, repaired_id, method FROM identity.snapshot_id_repair ORDER BY raw_id").fetchall()
    assert rows == [("KEH-8493", "KEH-8490", "snapshot_same_account_one_edit")]
    assert con.execute("SELECT count(*) FROM identity.snapshot_id_repair WHERE raw_id = 'AAA-0000'").fetchone()[0] == 0
    observed_crm_on_or_before(con)
    repair_case_customers(con)
    repaired_cases = con.execute("SELECT case_id, repaired_id FROM identity.case_customer_repair").fetchall()
    assert repaired_cases == [("CS-2024-000001", "KEH-8490")]
    repair_contact_cases(con)
    contacts = con.execute("SELECT contact_id, repaired_case_id FROM identity.contact_case_repair ORDER BY contact_id").fetchall()
    assert contacts == [("CT-1", "CS-2025-168538")]


def test_c360_does_not_duplicate_two_accounts():
    con = duckdb.connect()
    con.execute("CREATE SCHEMA gold")
    con.execute(
        """
        CREATE TABLE gold.golden_person AS
        SELECT 'G-1' AS golden_id, DATE '2026-09-28' AS as_of_date, 'rel-1' AS release_id,
               'crm_anchored' AS identity_status, true AS cease_contact,
               false AS national_dncl_telemarketing_only
        """
    )
    con.execute(
        """
        CREATE TABLE gold.primary_edge (
          golden_id VARCHAR, account_key VARCHAR, dpd INTEGER, past_due DECIMAL(20,2), currency VARCHAR
        )
        """
    )
    con.execute(
        """
        INSERT INTO gold.primary_edge VALUES
          ('G-1', 'CARDS:C-1', 10, 100.00, 'CAD'),
          ('G-1', 'CARDS:C-2', NULL, 50.00, 'CAD'),
          ('G-1', 'DEPOSITS:USD-1', 0, 20.00, 'USD')
        """
    )
    build_c360(con)
    row = con.execute("SELECT n_accounts, max_dpd_primary_all, n_accounts_dpd_unknown, past_due_cad, past_due_usd FROM gold.c360_customer").fetchone()
    assert row[0] == 3
    assert row[1] == 10
    assert row[2] == 1
    assert float(row[3]) == 150
    assert float(row[4]) == 20
    assert con.execute("SELECT count(*) FROM gold.c360_customer").fetchone()[0] == 1


def test_duplicate_primary_edge_refuses_the_sum():
    con = duckdb.connect()
    con.execute("CREATE SCHEMA gold")
    con.execute("CREATE TABLE gold.golden_person AS SELECT 'G-1' golden_id, DATE '2026-09-28' as_of_date, 'r' release_id, 'crm_anchored' identity_status, false cease_contact, false national_dncl_telemarketing_only")
    con.execute("CREATE TABLE gold.primary_edge AS SELECT 'G-1' golden_id, 'CARDS:C-1' account_key, 1 dpd, 10.00::DECIMAL(20,2) past_due, 'CAD' currency UNION ALL SELECT 'G-1', 'CARDS:C-1', 1, 10.00, 'CAD'")
    try:
        build_c360(con)
    except RuntimeError as exc:
        assert "not unique" in str(exc)
    else:
        raise AssertionError("duplicate primary edge was summed")
