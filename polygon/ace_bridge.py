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
import time
from pathlib import Path
from typing import Any

from . import normalize, submission, tasks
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


def lab_sha() -> str:
    """The lab commit whose ACE produced the candidate (audit 2026-12-14: no placeholder provenance)."""
    import os
    import re
    import subprocess

    value = os.environ.get("GITHUB_SHA", "")
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        try:
            value = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                check=True,  # noqa: S603,S607
                cwd=COGNITIVE.parent,
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            value = ""
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise RuntimeError("the lab commit is unknown; refusing to write placeholder provenance")
    return value


def examples(task: tasks.Task, seed: int = 20261214, count: int = 12) -> list[tuple[list[int], object]]:
    rng = random.Random(seed)
    inputs = [[], [3, 1, 3, 2, 1], [5, 5, 5], [4, 3, 2, 1]]
    if task.inputs is not None:  # solve tasks bring their own input distribution
        inputs = [[]] + [task.inputs(rng)[:8] for _ in range(count - 1)]
        return [(list(x), task.reference(list(x))) for x in inputs]
    inputs += [[rng.randint(0, 6) for _ in range(rng.randint(1, 8))] for _ in range(count - len(inputs))]
    return [(list(x), task.reference(list(x))) for x in inputs]


def solve_expression(node: Any, depth: int = 0) -> str | None:
    """Translate any ACE DSL program into a Python expression inside the wider solve-task policy (0.7.0): list
    operations become slices and comprehensions, empty-list defaults become conditional expressions."""
    _, _, Call, Var, _ = _ace()
    v, i = f"v{depth}", f"i{depth}"
    if isinstance(node, Var):
        return "values"
    if not isinstance(node, Call):
        value = getattr(node, "value", None)
        return str(value) if isinstance(value, int) else None
    args = [solve_expression(a, depth + 1) for a in node.args]
    if any(a is None for a in args):
        return None
    a = args[0]
    p = node.param
    lists = {
        "sort": f"sorted({a})",
        "reverse": f"({a})[::-1]",
        "take": f"({a})[:{p}]",
        "drop": f"({a})[{p}:]",
        "unique": f"[{v} for {i}, {v} in enumerate({a}) if {v} not in ({a})[:{i}]]",
        "filter_gt": f"[{v} for {v} in {a} if {v} > {p}]",
        "filter_lt": f"[{v} for {v} in {a} if {v} < {p}]",
        "filter_eq": f"[{v} for {v} in {a} if {v} == {p}]",
        "filter_even": f"[{v} for {v} in {a} if {v} % 2 == 0]",
        "filter_odd": f"[{v} for {v} in {a} if {v} % 2 == 1]",
        "map_add": f"[{v} + ({p}) for {v} in {a}]",
        "map_mul": f"[{v} * ({p}) for {v} in {a}]",
        "map_mod": f"[{v} % {p} for {v} in {a}]",
        "map_abs": f"[abs({v}) for {v} in {a}]",
        "map_neg": f"[-{v} for {v} in {a}]",
        "sum": f"sum({a})",
        "len": f"len({a})",
        "max": f"(max({a}) if {a} else 0)",
        "min": f"(min({a}) if {a} else 0)",
        "head": f"(({a})[0] if {a} else 0)",
        "last": f"(({a})[-1] if {a} else 0)",
        "add_k": f"(({a}) + ({p}))",
        "mul_k": f"(({a}) * ({p}))",
    }
    if node.op in ("concat", "add", "sub") and len(args) == 2:
        sign = "-" if node.op == "sub" else "+"
        return f"(({args[0]}) {sign} ({args[1]}))"
    return lists.get(node.op)


def to_python(expr: Any, task: tasks.Task) -> str | None:
    """Translate an ACE program to a policy-conforming Python function, or None when there is no translation."""
    _, _, Call, Var, _ = _ace()
    if task.kind == "solve":
        text = solve_expression(expr)
        if text is None:
            return None
        source = f"def {task.function}(values):\n    return {text}\n"
        try:
            tasks.check_source(source, task)
        except tasks.PolicyError:
            return None
        return source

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
        source = (
            f"def {name}(values):\n    seen = set()\n    result = []\n    for value in values:\n"
            "        if value not in seen:\n            seen.add(value)\n            result.append(value)\n"
            "    return result\n"
        )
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


def search_key(task: tasks.Task) -> str:
    """Everything the search result depends on: the task, the seeded examples, the limits and ACE's search code."""
    digest = hashlib.sha256(f"{task.digest()} {MAX_SIZE} {MAX_CANDIDATES} {examples(task)}".encode())
    for path in [Path(__file__), *sorted((COGNITIVE / "ace" / "program_learning").rglob("*.py"))]:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def remember(report: Path, seen: Path) -> None:
    """Keep the key of every finished search; runs with the publication, so a lost session is searched again."""
    known = json.loads(seen.read_text(encoding="utf-8")) if seen.exists() else {}
    if report.exists():
        for task_id, row in json.loads(report.read_text(encoding="utf-8"))["tasks"].items():
            known[task_id] = row["key"]
    seen.write_text(json.dumps(known, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def propose(ledger_path: Path, out: Path, seen: dict[str, str] | None = None) -> dict[str, Any]:
    ace, synthesizer, _, _, to_text = _ace()
    judged: dict[str, set[str]] = {}
    if ledger_path.exists():
        for record in Ledger(ledger_path).records():
            candidate = record["candidate"]
            judged.setdefault(record["task"]["id"], set()).add(candidate.get("structure_sha256") or candidate["sha256"])
    out.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"schema": "lab-ace@1", "ace_version": ace.__version__, "tasks": {}}
    records = list(Ledger(ledger_path).records()) if ledger_path.exists() else []
    offered = tasks.open_ids(records)
    for task in tasks.REGISTRY.values():
        if task.id not in offered:
            continue
        key = search_key(task)
        if (seen or {}).get(task.id) == key:  # deterministic: 4 minutes of every session repeated the same searches
            report["tasks"][task.id] = {"key": key, "status": "unchanged"}
            continue
        started = time.monotonic()
        found = synthesizer.synthesize(examples(task), max_size=MAX_SIZE, max_candidates=MAX_CANDIDATES)
        row: dict[str, Any] = {"key": key, "status": found.status, "candidates": found.candidates}
        if found.expr is not None:
            row["program"] = to_text(found.expr)
            source = to_python(found.expr, task)
            if source is None:
                row["outcome"] = "no_python_translation"
            elif normalize.structure_digest(source) in judged.get(task.id, set()):
                row["outcome"] = "already_judged"
            else:
                document = {
                    "schema": submission.SCHEMA,
                    "project": "lab",
                    "project_sha": lab_sha(),
                    "task": task.id,
                    "source": source,
                    "prediction": {"p_accept": 0.9},
                    "generator": {
                        "kind": "search",
                        "name": "ace-synthesizer",
                        "ace_version": ace.__version__,
                        "program": row["program"],
                        "cost": {"seconds": round(time.monotonic() - started, 2)},
                    },
                }
                submission.parse(document)
                (out / f"ace-{task.id}.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
                row["outcome"] = "submitted"
        report["tasks"][task.id] = row
    (out / "ace-report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--seen", type=Path, help="keys of finished searches (lab-ledger/ace-search.json)")
    parser.add_argument("--remember", type=Path, metavar="REPORT", help="add this report's keys to --seen and stop")
    args = parser.parse_args(argv)
    if args.remember:
        if not args.seen:
            parser.error("--remember needs --seen")
        remember(args.remember, args.seen)
        return 0
    if not args.ledger or not args.out:
        parser.error("--ledger and --out are required")
    seen = json.loads(args.seen.read_text(encoding="utf-8")) if args.seen and args.seen.exists() else {}
    report = propose(args.ledger, args.out, seen)
    print(json.dumps({k: v.get("outcome", v["status"]) for k, v in report["tasks"].items()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
