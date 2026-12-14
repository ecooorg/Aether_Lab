"""Evaluate one submission end to end and write one evidence record.

refuse (contract or trust policy) -> static policy check -> isolated correctness run on hidden fixtures, verified by
the independent reference in the parent -> isolated benchmark -> acceptance rule -> ledger.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__, benchmark, isolation, submission, tasks
from .evidence import Ledger

EVALUATOR = {"name": "polygon.evaluate", "version": __version__, "benchmark": "interleaved_paired@1"}


def _body(sub: submission.Submission, verdict: str, reasons: list[str], novel: bool = False,
          extra: dict[str, Any] | None = None) -> dict[str, Any]:
    task = tasks.get(sub.task_id)
    return {"kind": "candidate_evaluation", "verdict": verdict, "reasons": reasons, "novel": novel,
            "task": {"id": task.id, "digest": task.digest()},
            "candidate": {"sha256": sub.candidate_sha256, "parent_sha256": sub.parent_sha256},
            "project": {"id": sub.project, "sha": sub.project_sha}, "generator": sub.generator,
            "evaluator": EVALUATOR, **(extra or {})}


def evaluate(sub: submission.Submission, ledger: Ledger, *, measure: bool = True,
             limits: isolation.Limits = isolation.DEFAULT_LIMITS) -> dict[str, Any]:
    allowed, why = submission.may_execute(sub)
    if not allowed:
        return ledger.append(_body(sub, "refused", [why]))
    task = tasks.get(sub.task_id)
    try:
        tasks.check_source(sub.source, task)
    except tasks.PolicyError as error:
        return ledger.append(_body(sub, "rejected", [f"policy: {error}"]))
    inputs = {f"h{i}": values for i, values in enumerate(isolation.hidden_fixtures())}
    answer = isolation.run_child({"task": task.id, "source": sub.source, "inputs": inputs, "measure": False},
                                 limits=limits)
    if answer.get("status") != "ok":
        return ledger.append(_body(sub, "failed", [f"correctness run: {answer.get('reason', 'unknown')}"]))
    problems = isolation.verify_outputs(inputs, answer.get("outputs"), task.reference, task.output)
    if problems:
        return ledger.append(_body(sub, "rejected", [f"correctness: {len(problems)} hidden inputs differ"]))
    if not measure:
        return ledger.append(_body(sub, "rejected", ["correct, benchmark not run"]))
    timed = isolation.run_child({"task": task.id, "source": sub.source, "inputs": {}, "measure": True}, limits=limits)
    measurement = timed.get("measurement")
    if timed.get("status") != "ok" or not isinstance(measurement, dict):
        return ledger.append(_body(sub, "failed", [f"benchmark run: {timed.get('reason', 'no measurement')}"]))
    decision = benchmark.evaluate(measurement, task.no_regression_sets)
    accepted = decision["verdict"] == "accepted"
    novel = accepted and sub.candidate_sha256 not in ledger.accepted_digests(task.id)
    summary = {k: decision[k] for k in ("min_median_ratio", "median_of_median_ratios", "max_noise", "worst_spread")}
    return ledger.append(_body(sub, decision["verdict"], list(decision["reasons"]), novel, {"benchmark": summary}))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submissions", type=Path, nargs="+")
    parser.add_argument("--ledger", type=Path, default=Path("ledger/evidence.jsonl"))
    parser.add_argument("--sources", type=Path, default=None, help="write each evaluated source as TASK/SHA256.py")
    parser.add_argument("--no-measure", action="store_true")
    args = parser.parse_args(argv)
    refused = 0
    for path in args.submissions:
        try:
            sub = submission.parse(json.loads(path.read_text(encoding="utf-8")))
        except (submission.SubmissionError, json.JSONDecodeError, OSError) as error:
            print(f"{path}: refused: {error}", file=sys.stderr)
            refused += 1
            continue
        record = evaluate(sub, Ledger(args.ledger), measure=not args.no_measure)
        if args.sources is not None:
            target = args.sources / sub.task_id / f"{sub.candidate_sha256}.py"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(sub.source, encoding="utf-8")
        summary = {k: record[k] for k in ("verdict", "novel", "reasons")}
        print(json.dumps({"file": str(path), **summary}, sort_keys=True))
    return 2 if refused == len(args.submissions) else 0


if __name__ == "__main__":
    raise SystemExit(main())
