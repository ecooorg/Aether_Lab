"""External checkpoints of the evidence chain (``lab-checkpoint@1``, 0.10.0).

The ledger is hash-chained, but whoever can push to ``lab-ledger`` could in principle rewrite the whole chain
consistently. A daily checkpoint pins the chain head, the record count and the file digest at a known time; the
workflow ``lab-checkpoint.yml`` signs it with a GitHub artifact attestation (Sigstore, recorded outside this
repository), as Aether_Genesis does for its evidence. Each new checkpoint also checks that every earlier checkpoint's
head is still the record at the same position, so a rewritten history is detected even if it is internally consistent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import __version__
from .evidence import GENESIS, Ledger

SCHEMA = "lab-checkpoint@1"


class CheckpointError(ValueError):
    """The ledger no longer contains a head pinned by an earlier checkpoint."""


def earlier(directory: Path) -> list[dict[str, Any]]:
    if not directory.exists():
        return []
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(directory.glob("*.json"))]


def check_continuity(ledger: Ledger, previous: list[dict[str, Any]]) -> None:
    ids = [record["id"] for record in ledger.records()]
    for checkpoint in previous:
        count, head = int(checkpoint["records"]), checkpoint["head"]
        found = ids[count - 1] if 0 < count <= len(ids) else (GENESIS if count == 0 else None)
        if found != head:
            raise CheckpointError(f"checkpoint {checkpoint['created_at']}: record {count} is no longer {head[:12]}")


def make(ledger: Ledger, previous: list[dict[str, Any]]) -> dict[str, Any]:
    count = ledger.verify()
    check_continuity(ledger, previous)
    data = ledger.path.read_bytes() if ledger.path.exists() else b""
    return {
        "schema": SCHEMA,
        "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "records": count,
        "head": ledger.head(),
        "evidence_sha256": hashlib.sha256(data).hexdigest(),
        "lab_version": __version__,
        "lab_sha": os.environ.get("GITHUB_SHA", ""),
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "checked_earlier_checkpoints": len(previous),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--checkpoints", type=Path, required=True, help="directory of earlier checkpoints")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        checkpoint = make(Ledger(args.ledger), earlier(args.checkpoints))
    except (CheckpointError, ValueError) as error:
        print(f"checkpoint refused: {error}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(checkpoint, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: checkpoint[k] for k in ("records", "head", "checked_earlier_checkpoints")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
