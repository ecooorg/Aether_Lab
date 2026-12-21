"""Program-schema search as a lab research generator (owner decision 2026-12-18, plan item: port Genesis's strongest
mechanism into the shared lab and compare it with Reverse).

Genesis's ``genesis-program-schema-search`` found 31 novel accepted candidates in 79 attempts (0.39), the best rate of
any generator by then. This module runs the same schema library (``schema_programs``, a copy) inside the lab as the
generator ``lab-schema-search`` of project ``lab`` (class research, kind ``search``): it fills each schema's holes,
keeps only programs that pass the task's published policy, reproduce every public example, keep every declared
property and do not crash on ``[]`` or ``[0]``, and skips structures the lab has already judged for that task. The
checks evaluate trusted closures, never the generated source text; the lab's evaluate job executes candidates in
its own sandbox as for every other generator. No secrets, no model.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import export, normalize, schema_programs, submission
from .ace_bridge import lab_sha
from .evidence import Ledger

NAME = "lab-schema-search"
PER_SESSION = 6
TRANSFORMS: dict[str, Callable[[list[int]], list[list[int]]]] = {
    "permutation": lambda v: [v[::-1], sorted(v), v[1:] + v[:1]],
    "duplication": lambda v: [v + v],
    "reversal": lambda v: [v[::-1]],
}


RANDOM_INPUTS = [
    [rng.randint(-12, 12) for _ in range(rng.randint(1, 12))] for rng in [random.Random(20261218)] for _ in range(40)
]


def consistent(function: Callable[[list[int]], Any], task: dict[str, Any]) -> bool:
    """Every public example, every declared property on the examples, and no crash on [] or [0]."""
    examples = task.get("examples") or []
    if not examples:
        return False
    try:
        for example in examples:
            values = list(example["input"])
            result = function(list(values))
            if result != example["output"]:
                return False
            for prop in task.get("properties") or []:
                for changed in TRANSFORMS.get(prop, lambda v: [])(values):
                    if function(list(changed)) != result:
                        return False
        for edge in ([], [0]):
            function(list(edge))
        for values in RANDOM_INPUTS:  # declared properties also hold on seeded random inputs
            result = function(list(values))
            for prop in task.get("properties") or []:
                for changed in TRANSFORMS.get(prop, lambda v: [])(values):
                    if function(list(changed)) != result:
                        return False
    except (TypeError, ValueError, IndexError, ZeroDivisionError, KeyError):
        return False
    return True


def plan(offered: dict[str, Any], judged: dict[str, set[str]], count: int) -> list[tuple[str, str, str]]:
    """(task, source, schema): round robin over tasks, simplest schema first, never an already judged structure."""
    queues = []
    for task_id in sorted(offered):
        task = offered[task_id]
        queue, seen = [], set(judged.get(task_id, set()))
        for schema, (source, function) in schema_programs.programs(task):
            structure = normalize.structure_digest(source)
            if structure in seen:
                continue
            if schema_programs.policy_ok(source, task) and consistent(function, task):
                seen.add(structure)
                queue.append((source, schema))
        if queue:
            queue.sort(key=lambda item: not schema_programs.mentions_stated(item[0], task))
            queues.append((task_id, queue))
    picks: list[tuple[str, str, str]] = []
    while len(picks) < count and any(queue for _, queue in queues):
        for task_id, queue in queues:
            if queue and len(picks) < count:
                source, schema = queue.pop(0)
                picks.append((task_id, source, schema))
    return picks


def propose(ledger_path: Path, out: Path, count: int = PER_SESSION) -> dict[str, Any]:
    records = list(Ledger(ledger_path).records()) if ledger_path.exists() else []
    judged: dict[str, set[str]] = {}
    for record in records:
        candidate = record["candidate"]
        judged.setdefault(record["task"]["id"], set()).add(candidate.get("structure_sha256") or candidate["sha256"])
    offered = export.build(records)["tasks"]
    started = time.monotonic()
    picks = plan(offered, judged, count)
    seconds = round((time.monotonic() - started) / max(1, len(picks)), 4)
    out.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"schema": "lab-schema-search@1", "offered": len(offered), "submitted": []}
    for index, (task_id, source, schema) in enumerate(picks):
        document = {
            "schema": submission.SCHEMA,
            "project": "lab",
            "project_sha": lab_sha(),
            "task": task_id,
            "source": source,
            "prediction": {"p_accept": 0.6},
            "generator": {
                "kind": "search",
                "name": NAME,
                "program_schema": schema,
                "origin": "Aether_Genesis scripts/lab_programs.py",
                "cost": {"seconds": seconds},
            },
        }
        submission.parse(document)
        (out / f"schema-{index:02d}-{task_id}.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        report["submitted"].append({"task": task_id, "schema": schema})
    (out / "schema-report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--count", type=int, default=PER_SESSION)
    args = parser.parse_args(argv)
    report = propose(args.ledger, args.out, max(0, min(args.count, 12)))
    print(json.dumps({"submitted": len(report["submitted"]), "offered": report["offered"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
