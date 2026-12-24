"""Publish the task contract as data (``lab-tasks@1``) so projects can generate candidates without lab code.

0.11.0 (additive): every task lists its metamorphic ``properties`` (``polygon/metamorphic.py``), and speed tasks
also get public ``examples``, so both projects can discard wrong candidates before submitting. The same data goes to
every project."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from . import __version__, metamorphic, solve_tasks, tasks
from .evidence import Ledger

SCHEMA = "lab-tasks@1"


# Speed tasks accept only tasks.BASE_NODES. Generators kept submitting `x in seen`, arithmetic and `pass`
# (about 50 rejected candidates by 2026-12-18) because the old text named only what is allowed; it now also
# names the common refusals.
SPEED_SYNTAX = (
    "def, assignment, for, if/else, membership test `not in` only, calls, list literals, subscripts, return. "
    "Not allowed: the `in` test (use `if x not in seen:` with an `else:` branch), `not` and other unary "
    "operators, arithmetic operators (+ - * / // %), augmented assignment, `pass`, while, comprehensions, "
    "boolean operators, dict or set literals, lambda, imports"
)


def build(records: list[dict[str, object]] | None = None) -> dict[str, object]:
    """Only open tasks are published: fixed tasks plus the unlocked levels of the generated families."""
    offered = tasks.open_ids(records or [])
    return {
        "schema": SCHEMA,
        "lab_version": __version__,
        "locked_levels": len(tasks.REGISTRY) - len(offered),
        "tasks": {
            t.id: {
                "description": t.description,
                "function": t.function,
                "output": t.output,
                "digest": t.digest(),
                "baseline": t.baseline_source(),
                "names": sorted(t.policy.names),
                "calls": sorted(t.policy.calls),
                "methods": sorted([list(m) for m in t.policy.methods]),
                "no_regression_sets": list(t.no_regression_sets),
                "syntax": SPEED_SYNTAX,
                "properties": list(metamorphic.properties(t.id)),
                "policy": policy(t),
                **_solve_fields(t),
            }
            for t in tasks.REGISTRY.values()
            if t.id in offered
        },
    }


def policy(task: tasks.Task) -> dict[str, list[str]]:
    """The exact allowlists of ``tasks.check_source`` as data (additive, 2026-12-24): 246 of Reverse's 269 rejects
    were syntax a project could have refused itself, but the published text names the rules only in prose."""
    solve = task.kind == "solve"
    nodes = solve_tasks.NODES if solve else tasks.BASE_NODES
    return {
        "nodes": sorted(node.__name__ for node in nodes),
        "attributes": sorted(solve_tasks.METHODS) if solve else [],
    }


def _solve_fields(task: tasks.Task) -> dict[str, object]:
    """Speed tasks keep their former fields; solve tasks add kind, rules and examples (correctness is judged)."""
    if task.kind == "speed":
        return {"kind": "speed", "examples": speed_examples(task)}
    return {
        "kind": task.kind,
        "rules": solve_tasks.RULES,
        "examples": task.examples(),
        "syntax": solve_tasks.RULES,
        "names": [],
        "methods": [],
    }


def speed_examples(task: tasks.Task, count: int = 6) -> list[dict[str, object]]:
    """Public examples for speed tasks (0.11.0): fixed small lists with repeats, never the hidden inputs."""
    rng = random.Random(7)
    inputs = [[3, 1, 2], [5, 5, 1, 2, 5]] + [
        [rng.randint(-3, 6) for _ in range(rng.randint(0, 9))] for _ in range(count - 2)
    ]
    return [{"input": x, "output": task.reference(list(x))} for x in inputs]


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
