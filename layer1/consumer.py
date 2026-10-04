"""Read a published release without the source folder."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import duckdb


def smoke_test(current_path: Path) -> dict:
    pointer = json.loads(current_path.read_text(encoding="utf-8"))
    relative_manifest = pointer["manifest_path"]
    if Path(relative_manifest).is_absolute() or ".." in Path(relative_manifest).parts:
        raise RuntimeError("manifest path escapes the release")
    manifest_path = (current_path.parent / relative_manifest).resolve()
    if not manifest_path.is_relative_to(current_path.parent.resolve()):
        raise RuntimeError("manifest path escapes the release")
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pointer["manifest_sha256"]:
        raise RuntimeError("CURRENT.json manifest hash does not match RELEASE.json")
    manifest = json.loads(raw.decode("utf-8"))
    if manifest["release_id"] != pointer["release_id"]:
        raise RuntimeError("CURRENT.json release id does not match the manifest")
    c360 = _product_file(manifest_path, manifest, "c360_customer")
    products = manifest["products"]
    product_items = products if isinstance(products, list) else [
        {"name": name, "path": path} for name, path in products.items()
    ]
    con = duckdb.connect()
    try:
        opened = {}
        for item in product_items:
            path = _product_file(manifest_path, manifest, item["name"])
            opened[item["name"]] = con.execute(
                "SELECT count(*) FROM read_parquet(?)", [str(path)]
            ).fetchone()[0]
        count = opened["c360_customer"]
        described = [
            row[0]
            for row in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [str(c360)]).fetchall()
        ]
    finally:
        con.close()
    if len(opened) != len(product_items):
        raise RuntimeError("a published product could not be opened")
    if len(described) != 134:
        raise RuntimeError(f"c360_customer has {len(described)} columns")
    schemas = pointer.get("schemas") or {}
    if "c360_customer" in schemas:
        expected = [column["name"] for column in schemas["c360_customer"]]
        if described != expected:
            raise RuntimeError("c360_customer parquet columns do not match CURRENT.json schemas")
    return {
        "release_id": manifest["release_id"],
        "status": manifest.get("status"),
        "gate_A": manifest.get("gate_A"),
        "c360_rows": count,
        "c360_columns": len(described),
        "products_opened": len(opened),
        "schema_products": len(schemas),
    }


def _product_file(manifest_path: Path, manifest: dict, name: str) -> Path:
    products = manifest["products"]
    if isinstance(products, dict):
        relative = products[name]
    else:
        relative = next(item["path"] for item in products if item["name"] == name)
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise RuntimeError("product path escapes the release")
    path = (manifest_path.parent / relative).resolve()
    if not path.is_relative_to(manifest_path.parent.resolve()):
        raise RuntimeError("product path escapes the release")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--current", required=True)
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args(argv)
    if args.smoke_test:
        print(json.dumps(smoke_test(Path(args.current))))
    return 0
