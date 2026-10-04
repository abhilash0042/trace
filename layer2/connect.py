"""Read-only DuckDB over the raw release and the published Layer 1 gold.

Bronze views keep the names the exam SQL already uses. Gold views are the
parquet products named in RELEASE.json. connect() refuses a pointer that is
not the pinned Gate A release.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "maple_data" / "maple_collections_release"
DATA = RELEASE / "data"
OUT = ROOT / "out"
CURRENT = OUT / "CURRENT.json"
AS_OF = "2026-09-28"

EXPECTED_RELEASE_ID = "layer1-asof-2026-09-28-r2"
EXPECTED_ARCHIVE_SHA256 = "450703a5f5f131c1bca656ea4933b88aa8761d708369bdba5e4ed36dd7a932db"
EXPECTED_C360_ROWS = 1_041_604

_BRONZE = (
    "promises_to_pay",
    "collections_cases",
    "contact_history",
    "card_accounts",
    "loan_accounts",
    "agents",
    "call_transcripts",
    "deposit_accounts",
    "account_monthly_snapshot",
)

_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_pins: dict[int, "ReleasePin"] = {}


@dataclass
class ReleasePin:
    manifest: dict
    gold_open_book: int
    unlinked_cases: int


class ReleaseError(RuntimeError):
    """The Layer 1 pointer does not match the release Layer 2 is pinned to."""


def connection_pin(con: duckdb.DuckDBPyConnection) -> ReleasePin:
    pin = _pins.get(id(con))
    if pin is None:
        raise ReleaseError("connect() did not open this connection")
    return pin


def connect() -> duckdb.DuckDBPyConnection:
    if not DATA.exists():
        raise FileNotFoundError(f"Release data not found at {DATA}")
    pointer, manifest, gold_dir = _load_release()
    _require_release(pointer, manifest, None)
    _verify_hashes(gold_dir, manifest)
    con = duckdb.connect()
    con.execute("SET memory_limit='6GB'")
    _create_bronze(con)
    _create_gold(con, gold_dir, manifest)
    counted, distinct = con.execute(
        "SELECT count(*), count(DISTINCT golden_id) FROM gold.c360_customer"
    ).fetchone()
    _require_release(pointer, manifest, counted)
    if distinct != counted:
        raise ReleaseError(f"c360_customer has {counted - distinct} duplicate golden ids")
    open_book = con.execute(
        "SELECT count(*) FROM gold.case_registry WHERE outcome IS NULL OR outcome = ''"
    ).fetchone()[0]
    unlinked = con.execute(
        """
        SELECT count(*)
        FROM collections_cases c
        ANTI JOIN case_registry k ON k.case_id = c.case_id
        """
    ).fetchone()[0]
    _pins[id(con)] = ReleasePin(manifest, open_book, unlinked)
    return con


def _load_release() -> tuple[dict, dict, Path]:
    if not CURRENT.exists():
        raise ReleaseError(f"Layer 1 pointer not found at {CURRENT}")
    pointer = json.loads(CURRENT.read_text(encoding="utf-8"))
    directory = pointer.get("directory")
    if not directory or Path(directory).name != directory or ".." in directory:
        raise ReleaseError("CURRENT.json directory must be a single folder name under out/")
    gold_dir = (OUT / directory).resolve()
    if gold_dir.parent != OUT.resolve():
        raise ReleaseError(f"Release directory escapes out/: {gold_dir}")
    manifest_path = gold_dir / "RELEASE.json"
    if not manifest_path.exists():
        raise ReleaseError(f"RELEASE.json not found at {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return pointer, manifest, gold_dir


def _require_release(pointer: dict, manifest: dict, c360_rows: int) -> None:
    problems: list[str] = []
    if pointer.get("release_id") != EXPECTED_RELEASE_ID:
        problems.append(f"pointer release_id is {pointer.get('release_id')!r}")
    if manifest.get("release_id") != EXPECTED_RELEASE_ID:
        problems.append(f"manifest release_id is {manifest.get('release_id')!r}")
    if pointer.get("release_id") != manifest.get("release_id"):
        problems.append("pointer release_id does not match RELEASE.json")
    if manifest.get("status") != "valid":
        problems.append(f"status is {manifest.get('status')!r}")
    if manifest.get("gate_A") is not True:
        problems.append(f"gate_A is {manifest.get('gate_A')!r}")
    if manifest.get("as_of_date") != AS_OF:
        problems.append(f"as_of_date is {manifest.get('as_of_date')!r}")
    source = manifest.get("source") or {}
    if source.get("archive_sha256") != EXPECTED_ARCHIVE_SHA256:
        problems.append("archive sha256 does not match the pin")
    published = _product_rows(manifest, "c360_customer")
    if published != EXPECTED_C360_ROWS:
        problems.append(f"manifest c360 rows are {published}")
    if c360_rows is not None and c360_rows != EXPECTED_C360_ROWS:
        problems.append(f"c360_customer has {c360_rows} rows")
    if problems:
        raise ReleaseError("Refusing Layer 1 release: " + "; ".join(problems))


def _product_rows(manifest: dict, name: str) -> int | None:
    for product in manifest.get("products") or []:
        if product.get("name") == name:
            return product.get("rows")
    return None


def _create_bronze(con: duckdb.DuckDBPyConnection) -> None:
    data = DATA.as_posix()
    con.execute(
        f"""
        CREATE SCHEMA bronze;
        CREATE VIEW promises_to_pay AS
        SELECT * FROM read_csv_auto('{data}/promises_to_pay.csv', header=true);
        CREATE VIEW collections_cases AS
        SELECT * FROM read_csv_auto('{data}/collections_cases.csv', header=true);
        CREATE VIEW contact_history AS
        SELECT * FROM read_csv_auto('{data}/contact_history.csv', header=true);
        CREATE VIEW card_accounts AS
        SELECT * FROM read_csv_auto('{data}/card_accounts.csv', header=true);
        CREATE VIEW loan_accounts AS
        SELECT * FROM read_csv_auto('{data}/loan_accounts.csv', header=true);
        CREATE VIEW agents AS
        SELECT * FROM read_csv_auto('{data}/agents.csv', header=true);
        CREATE VIEW call_transcripts AS
        SELECT * FROM read_csv_auto('{data}/call_transcripts.csv', header=true);
        CREATE VIEW deposit_accounts AS
        SELECT * FROM read_csv_auto('{data}/deposit_accounts.csv', header=true);
        CREATE VIEW account_monthly_snapshot AS
        SELECT * FROM read_parquet('{data}/account_monthly_snapshot/**/*.parquet', hive_partitioning=true);
        """
    )
    for name in _BRONZE:
        con.execute(f"CREATE VIEW bronze.{name} AS SELECT * FROM main.{name}")


def _verify_hashes(gold_dir: Path, manifest: dict) -> None:
    for product in manifest.get("products") or []:
        path = _product_path(gold_dir, product)
        expected = product.get("sha256")
        actual = _sha256(path)
        if actual != expected:
            raise ReleaseError(f"sha256 mismatch for {product.get('name')}")


def _product_path(gold_dir: Path, product: dict) -> Path:
    name = product.get("name") or ""
    relative = product.get("path") or ""
    if not _NAME.match(name):
        raise ReleaseError(f"Unsafe gold product name: {name!r}")
    if name in _BRONZE:
        raise ReleaseError(f"Gold product {name} collides with a bronze view")
    if not relative or ".." in Path(relative).parts:
        raise ReleaseError(f"Unsafe gold path for {name}")
    path = (gold_dir / relative).resolve()
    if path.parent != gold_dir.resolve() and gold_dir.resolve() not in path.parents:
        raise ReleaseError(f"Product path escapes the release directory: {name}")
    if not path.is_file():
        raise ReleaseError(f"Missing gold product {name} at {path}")
    return path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _create_gold(con: duckdb.DuckDBPyConnection, gold_dir: Path, manifest: dict) -> None:
    con.execute("CREATE SCHEMA gold")
    for product in manifest.get("products") or []:
        name = product["name"]
        path = _product_path(gold_dir, product)
        quoted = path.as_posix().replace("'", "''")
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{quoted}')")
        con.execute(f"CREATE VIEW gold.{name} AS SELECT * FROM main.{name}")
