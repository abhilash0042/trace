"""One entry point. A failed preflight blocks every later stage."""

from __future__ import annotations

import argparse
import json
import sys

from layer1.bronze import run_bronze
from layer1.config import Settings
from layer1.preflight import run_preflight

STAGES = (
    "preflight",
    "bronze",
    "silver",
    "identity",
    "events",
    "gold",
    "c360",
    "validate",
    "publish",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m layer1.run")
    parser.add_argument("--stage", default="preflight", choices=[*STAGES, "all"])
    args = parser.parse_args(argv)
    settings = Settings.from_env()
    report = run_preflight(settings)
    print(json.dumps({"stage": "preflight", **report}, indent=2))
    if report["status"] != "ok":
        print("preflight failed; dependent stages are blocked", file=sys.stderr)
        return 2
    if args.stage == "preflight":
        return 0
    if args.stage in ("bronze", "all"):
        bronze = run_bronze(settings)
        print(json.dumps(bronze, indent=2))
        if bronze["status"] != "ok":
            print("bronze row counts do not match the pinned catalog", file=sys.stderr)
            return 2
    if args.stage == "bronze":
        return 0
    if args.stage in ("identity", "all"):
        from layer1.identity.current_book import run_current_book

        preview = run_current_book(settings)
        print(json.dumps(preview, indent=2))
        if preview["status"] != "ok":
            print("current-book preview failed", file=sys.stderr)
            return 2
    if args.stage == "identity":
        return 0
    if args.stage in ("publish", "all"):
        from layer1.publish import publish_release

        published = publish_release(settings)
        print(json.dumps(published, indent=2))
        if published["status"] != "ok":
            print("publication failed", file=sys.stderr)
            return 2
        return 0
    print("that stage is not executed in this build")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
