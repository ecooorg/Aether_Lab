"""Publish the task contract as data (``lab-tasks@1``) so projects can generate candidates without lab code."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__, solve_tasks, tasks
from .evidence import Ledger

SCHEMA = "lab-tasks@1"


def build(records: list[dict[str, object]] | None = None) -> dict[str, object]:
    """Only open tasks are published: fixed tasks plus the unlocked levels of the generated families."""
    offered = tasks.open_ids(records or [])
    return {"schema": SCHEMA, "lab_version": __version__, "locked_levels": len(tasks.REGISTRY) - len(offered),
            "tasks": {
        t.id: {"description": t.description, "function": t.function, "output": t.output, "digest": t.digest(),
               "baseline": t.baseline_source(), "names": sorted(t.policy.names), "calls": sorted(t.policy.calls),
               "methods": sorted([list(m) for m in t.policy.methods]), "no_regression_sets": list(t.no_regression_sets),
               "syntax": "def, assignment, for, if/else, `not in`, calls, list literals, subscripts, return",
               **_solve_fields(t)}
        for t in tasks.REGISTRY.values() if t.id in offered}}


def _solve_fields(task: tasks.Task) -> dict[str, object]:
    """Speed tasks keep their former fields; solve tasks add kind, rules and examples (correctness is judged)."""
    if task.kind == "speed":
        return {"kind": "speed"}
    return {"kind": task.kind, "rules": solve_tasks.RULES, "examples": task.examples(),
            "syntax": solve_tasks.RULES, "names": [], "methods": []}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, default=None)
    args = parser.parse_args(argv)
    records = list(Ledger(args.ledger).records()) if args.ledger and args.ledger.exists() else []
    args.out.write_text(json.dumps(build(records), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
