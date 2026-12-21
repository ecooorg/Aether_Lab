"""Status of the lab ledger: per project and task, attempts, accepted, novel accepted, refused and failed."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from . import __version__
from .evidence import Ledger

SCHEMA = "lab-status@1"


def build(ledger: Ledger) -> dict[str, object]:
    count = ledger.verify()
    table = ledger.summary()
    totals = {
        project: {
            key: sum(row[key] for row in rows.values())
            for key in ("attempts", "accepted", "novel", "refused", "failed")
        }
        for project, rows in table.items()
    }
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schema": SCHEMA,
        "lab_version": __version__,
        "generated_at": stamp,
        "records": count,
        "head": ledger.head(),
        "totals": totals,
        "by_task": table,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    status = build(Ledger(args.ledger))
    args.out.write_text(json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(status["totals"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
