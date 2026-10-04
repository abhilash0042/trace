"""The schema handoff matches the contract and can be read without source files."""

import json

from layer1.consumer import smoke_test
from layer1.contracts import c360_columns
from layer1.interface_fixture import FIXTURE_DIR, write_fixture

import duckdb


def test_fixture_release_matches_contract(tmp_path):
    destination = write_fixture(tmp_path)
    current = json.loads((destination / "CURRENT.json").read_text(encoding="utf-8"))
    report = smoke_test(destination / "CURRENT.json")
    assert report["c360_rows"] == 2
    assert report["status"] == "fixture"
    assert report["gate_A"] is False
    assert report["schema_products"] >= 20
    assert "valid_from" in {column["name"] for column in current["schemas"]["identity_map"]}
    con = duckdb.connect()
    for name, columns in current["schemas"].items():
        described = con.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(destination / f"{name}.parquet")],
        ).fetchall()
        assert [row[0] for row in described] == [column["name"] for column in columns]
    assert [column["name"] for column in current["schemas"]["c360_customer"]] == [
        column["name"] for column in c360_columns()
    ]


def test_checked_in_fixture_if_present():
    current = FIXTURE_DIR / "CURRENT.json"
    if not current.is_file():
        write_fixture()
    report = smoke_test(current)
    assert report["release_id"] == "fixture-interface-v4"
    assert report["c360_rows"] == 2
