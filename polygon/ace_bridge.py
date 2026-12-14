"""ACE as a lab generator (plan phase L4): the Aether Cognitive Engine's enumerative synthesizer proposes
candidates for lab tasks.

For each task ACE gets input/output examples computed with the lab's independent reference (trusted lab code),
synthesizes the smallest DSL program that fits them, and the program is translated into Python inside the task's
syntax policy. Only a small part of the DSL has such a translation (``x``, ``sort``, ``unique``, ``len``); a program
outside it is reported, not forced. Generator kind ``search``, project ``lab``. Runs in a job without secrets; the
DSL interpreter executes only DSL programs, never candidate Python.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any

from . import submission, tasks
from .evidence import Ledger

COGNITIVE = Path(__file__).resolve().parents[1] / "cognitive"
MAX_SIZE = 5
MAX_CANDIDATES = 60_000


def _ace() -> Any:
    if str(COGNITIVE) not in sys.path:
        sys.path.insert(0, str(COGNITIVE))
    import ace
    from ace.program_learning import synthesizer
    from ace.program_learning.dsl import Call, Var, to_text

    return ace, synthesizer, Call, Var, to_text


def examples(task: tasks.Task, seed: int = 20261214, count: int = 12) -> list[tuple[list[int], object]]:
    rng = random.Random(seed)
    inputs = [[], [3, 1, 3, 2, 1], [5, 5, 5], [4, 3, 2, 1]]
    if task.inputs is not None:  # solve tasks bring their own input distribution
        inputs = [[]] + [task.inputs(rng)[:8] for _ in range(count - 1)]
        return [(list(x), task.reference(list(x))) for x in inputs]
    inputs += [[rng.randint(0, 6) for _ in range(rng.randint(1, 8))] for _ in range(count - len(inputs))]
    return [(list(x), task.reference(list(x))) for x in inputs]


def to_python(expr: Any, task: tasks.Task) -> str | None:
    """Translate an ACE program to a policy-conforming Python function, or None when there is no translation."""
    _, _, Call, Var, _ = _ace()

    def expression(node: Any) -> str | None:
        if isinstance(node, Var):
            return "values"
        if not isinstance(node, Call) or node.param is not None or len(node.args) != 1:
            return None
        inner = node.args[0]
        if node.op in ("sort", "len") and isinstance(inner, Call) and inner.op == "unique" and not inner.param:
            body = expression(inner.args[0])  # order does not survive sort or len, so unique becomes set
            return None if body is None else f"{'sorted' if node.op == 'sort' else 'len'}(set({body}))"
        body = expression(inner)
        if body is None:
            return None
        return {"sort": f"sorted({body})", "len": f"len({body})"}.get(node.op)

    name = task.function
    if isinstance(expr, Call) and expr.op == "unique" and isinstance(expr.args[0], Var):
        source = (f"def {name}(values):\n    seen = set()\n    result = []\n    for value in values:\n"
                  "        if value not in seen:\n            seen.add(value)\n            result.append(value)\n"
                  "    return result\n")
    else:
        text = expression(expr)
        if text is None:
            return None
        source = f"def {name}(values):\n    return {text}\n"
    try:
        tasks.check_source(source, task)
    except tasks.PolicyError:
        return None
    return source


def propose(ledger_path: Path, out: Path) -> dict[str, Any]:
    ace, synthesizer, _, _, to_text = _ace()
    judged: dict[str, set[str]] = {}
    if ledger_path.exists():
        for record in Ledger(ledger_path).records():
            judged.setdefault(record["task"]["id"], set()).add(record["candidate"]["sha256"])
    out.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"schema": "lab-ace@1", "ace_version": ace.__version__, "tasks": {}}
    for task in tasks.REGISTRY.values():
        found = synthesizer.synthesize(examples(task), max_size=MAX_SIZE, max_candidates=MAX_CANDIDATES)
        row: dict[str, Any] = {"status": found.status, "candidates": found.candidates}
        if found.expr is not None:
            row["program"] = to_text(found.expr)
            source = to_python(found.expr, task)
            if source is None:
                row["outcome"] = "no_python_translation"
            elif hashlib.sha256(source.encode()).hexdigest() in judged.get(task.id, set()):
                row["outcome"] = "already_judged"
            else:
                document = {"schema": submission.SCHEMA, "project": "lab", "project_sha": "0" * 40,
                            "task": task.id, "source": source,
                            "generator": {"kind": "search", "name": "ace-synthesizer", "ace_version": ace.__version__,
                                          "program": row["program"]}}
                submission.parse(document)
                (out / f"ace-{task.id}.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
                row["outcome"] = "submitted"
        report["tasks"][task.id] = row
    (out / "ace-report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = propose(args.ledger, args.out)
    print(json.dumps({k: v.get("outcome", v["status"]) for k, v in report["tasks"].items()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
