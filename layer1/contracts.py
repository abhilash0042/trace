"""Load the versioned product contracts."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from layer1.config import ROOT

CONTRACT_DIR = ROOT / "contracts"


def c360_columns() -> list[dict]:
    document = yaml.safe_load((CONTRACT_DIR / "c360_customer.yaml").read_text(encoding="utf-8"))
    columns = document["columns"]
    names = [column["name"] for column in columns]
    if len(names) != len(set(names)):
        raise RuntimeError("c360 contract repeats a column name")
    if names[0] != "golden_id":
        raise RuntimeError("c360 contract must lead with golden_id")
    return columns


def products() -> list[dict]:
    document = yaml.safe_load((CONTRACT_DIR / "products.yaml").read_text(encoding="utf-8"))
    return document["products"]


def product_columns(name: str) -> list[dict]:
    """Column list for one published product. c360 is owned by its own contract."""
    if name == "c360_customer":
        return c360_columns()
    document = yaml.safe_load((CONTRACT_DIR / "product_schemas.yaml").read_text(encoding="utf-8"))
    if name not in document:
        raise RuntimeError(f"no schema for product {name}")
    columns = document[name]
    names = [column["name"] for column in columns]
    if len(names) != len(set(names)):
        raise RuntimeError(f"schema for {name} repeats a column name")
    return columns


def schema_catalog() -> dict[str, list[dict]]:
    catalog = {product["name"]: product_columns(product["name"]) for product in products()}
    for product in products():
        missing = [key for key in product["keys"] if key not in {column["name"] for column in catalog[product["name"]]}]
        if missing:
            raise RuntimeError(f"{product['name']} keys missing from its schema: {missing}")
    return catalog


def release_schema() -> dict:
    return json.loads((CONTRACT_DIR / "release.schema.json").read_text(encoding="utf-8"))
