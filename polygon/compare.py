"""C5.1 comparison of the architectures on the lab tasks (``lab-compare@1``), rebuilt from the ledger each session.

Per project and per generator: attempts, accepted, novel, novel per attempt, refused and failed; per task family
(speed / solve): the same counts and, for solve tasks, which tasks the project has solved. Every number is a count of
published evidence records; nothing here is a judgement.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import tasks
from .evidence import Ledger

KEYS = ("attempts", "accepted", "novel", "refused", "failed")


def _row() -> dict[str, Any]:
    return {key: 0 for key in KEYS}


def _add(row: dict[str, Any], record: dict[str, Any]) -> None:
    row["attempts"] += 1
    row["accepted"] += record["verdict"] == "accepted"
    row["novel"] += bool(record["novel"])
    row["refused"] += record["verdict"] == "refused"
    row["failed"] += record["verdict"] == "failed"


def build(ledger: Ledger, since: str = "") -> dict[str, Any]:
    projects: dict[str, Any] = {}
    for record in ledger.records():
        if since and record["created_at"] < since:
            continue
        task = tasks.REGISTRY.get(record["task"]["id"])
        family = task.kind if task else "unknown"
        project = projects.setdefault(record["project"]["id"], {"total": _row(), "by_generator": {}, "by_family": {},
                                                                 "solved": []})
        _add(project["total"], record)
        generator = (record.get("generator") or {}).get("name") or record["generator"].get("kind", "?")
        _add(project["by_generator"].setdefault(generator, _row()), record)
        _add(project["by_family"].setdefault(family, _row()), record)
        if family == "solve" and record["verdict"] == "accepted" and record["task"]["id"] not in project["solved"]:
            project["solved"].append(record["task"]["id"])
    for project in projects.values():
        for row in [project["total"], *project["by_generator"].values(), *project["by_family"].values()]:
            executed = row["attempts"] - row["refused"]
            row["novel_per_attempt"] = round(row["novel"] / executed, 4) if executed else None
        project["solved"].sort()
    solve_total = sum(1 for t in tasks.REGISTRY.values() if t.kind == "solve")
    return {"schema": "lab-compare@1", "since": since or None, "solve_tasks": solve_total,
            "projects": dict(sorted(projects.items()))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--since", default="")
    args = parser.parse_args(argv)
    args.out.write_text(json.dumps(build(Ledger(args.ledger), args.since), indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
