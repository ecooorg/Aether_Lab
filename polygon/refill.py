"""Task refill (0.14.0): keep every participant supplied with unsolved open tasks.

A task is fresh for a participant when it is open and the participant has no accepted record on it. When the fewest
fresh tasks over the participants is below ``--min-fresh``, the number of active generated families in
``config/curriculum.json`` grows by ``--step`` (never past the catalogue). Reads the ledger only; the workflow that
calls it commits the one-line config change.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import generated, tasks
from .evidence import Ledger


def fresh_counts(records: list[dict[str, Any]], participants: list[str]) -> dict[str, int]:
    offered = tasks.open_ids(records)
    solved: dict[str, set[str]] = {p: set() for p in participants}
    for r in records:
        project = r.get("project", {}).get("id")
        if r.get("verdict") == "accepted" and project in solved:
            solved[project].add(r["task"]["id"])
    return {p: len(offered - solved[p]) for p in participants}


def decide(current: int, counts: dict[str, int], min_fresh: int, step: int, limit: int) -> int:
    if not counts or min(counts.values()) >= min_fresh:
        return current
    return min(limit, current + step)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger-dir", type=Path, required=True)
    parser.add_argument("--projects", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=generated.CONFIG)
    parser.add_argument("--min-fresh", type=int, default=6)
    parser.add_argument("--step", type=int, default=3)
    args = parser.parse_args(argv)
    config = json.loads(args.projects.read_text(encoding="utf-8"))["projects"]
    participants = sorted(k for k, v in config.items() if v.get("role") == "participant")
    evidence = args.ledger_dir / "evidence.jsonl"
    records = list(Ledger(evidence).records()) if evidence.exists() else []
    counts = fresh_counts(records, participants)
    current = generated.active_count(args.config)
    limit = len(generated.catalogue())
    new = decide(current, counts, args.min_fresh, args.step, limit)
    print(json.dumps({"fresh": counts, "generated_families": current, "next": new, "limit": limit}))
    if new != current:
        args.config.write_text(
            json.dumps({"schema": "lab-curriculum@1", "generated_families": new}) + "\n", encoding="utf-8"
        )
    return 0 if new < limit or current < limit else 2


if __name__ == "__main__":
    sys.exit(main())
