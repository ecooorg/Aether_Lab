"""Evaluate one submission end to end and write one evidence record.

refuse (contract or trust policy) -> static policy check -> isolated correctness run on hidden fixtures, verified by
the independent reference in the parent, plus metamorphic checks where the task declares a property (0.10.0) ->
isolated benchmark -> acceptance rule -> ledger.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

from . import __version__, benchmark, external_timing, isolation, metamorphic, normalize, solve_tasks, submission, tasks
from .evidence import Ledger

EVALUATOR = {"name": "polygon.evaluate", "version": __version__, "benchmark": "external_paired@1"}
DEFAULT_SEED = 20261214
# Correctness evidence is sampled plus exhaustive on small inputs; it is never a formal proof (audit 2026-12-14).
VALIDATION = "hidden sampled inputs + every list of length <= 3 over a small domain; tested, not formally verified"


def environment() -> dict[str, str]:
    """Where the verdict was produced (audit 2026-12-14: reproducibility metadata)."""
    return {
        "python": platform.python_version(),
        "platform": platform.platform(terse=True),
        "runner_os": os.environ.get("RUNNER_OS", "local"),
        "image": os.environ.get("ImageVersion", ""),
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "lab_sha": os.environ.get("GITHUB_SHA", "")[:40],
    }


def fixture_seed() -> int:
    """Hidden inputs are drawn per evaluation run (LAB_FIXTURE_SEED, the workflow run id), so no fixed set can be
    memorised; the seed is recorded in the evidence so every verdict can be replayed."""
    text = os.environ.get("LAB_FIXTURE_SEED", "").strip()
    return int(text) if text.isdigit() else DEFAULT_SEED


def _body(
    sub: submission.Submission,
    verdict: str,
    reasons: list[str],
    novel: bool = False,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    task = tasks.get(sub.task_id)
    task_info = {"id": task.id, "digest": task.digest()}
    fixtures: dict[str, Any] = {"seed": fixture_seed(), "validation": VALIDATION}
    if metamorphic.properties(task.id):
        fixtures["metamorphic"] = list(metamorphic.properties(task.id))
    if task.kind != "speed":
        task_info["kind"] = task.kind
    klass = (
        "control"
        if sub.generator.get("kind") == "reference"
        else (submission.projects()[sub.project].get("role", "participant"))
    )
    return {
        "kind": "candidate_evaluation",
        "verdict": verdict,
        "reasons": reasons,
        "novel": novel,
        "class": klass,
        "task": task_info,
        "fixtures": fixtures,
        "environment": environment(),
        **({"provenance": sub.provenance} if sub.provenance else {}),
        "candidate": {
            "sha256": sub.candidate_sha256,
            "parent_sha256": sub.parent_sha256,
            "structure_sha256": normalize.structure_digest(sub.source),
        },
        **({"prediction": {"p_accept": sub.prediction}} if sub.prediction is not None else {}),
        "project": {"id": sub.project, "sha": sub.project_sha},
        "generator": sub.generator,
        "evaluator": EVALUATOR,
        **(extra or {}),
    }


def evaluate(
    sub: submission.Submission,
    ledger: Ledger,
    *,
    measure: bool = True,
    limits: isolation.Limits = isolation.DEFAULT_LIMITS,
) -> dict[str, Any]:
    allowed, why = submission.may_execute(sub)
    if not allowed:
        return ledger.append(_body(sub, "refused", [why]))
    task = tasks.get(sub.task_id)
    try:
        tasks.check_source(sub.source, task)
    except tasks.PolicyError as error:
        return ledger.append(_body(sub, "rejected", [f"policy: {error}"]))
    seed = fixture_seed()
    if task.kind == "solve" and task.inputs is not None:
        cases = solve_tasks.hidden_inputs(task.inputs, seed)
    else:
        cases = isolation.hidden_fixtures(seed)
    cases = cases + solve_tasks.small_exhaustive()
    inputs = {f"h{i}": values for i, values in enumerate(cases)}
    variants = metamorphic.variants(task.id, inputs, seed)
    child_inputs = {**inputs, **{name: values for name, (_, _, values) in variants.items()}}
    answer = isolation.run_child(
        {"task": task.id, "source": sub.source, "inputs": child_inputs, "measure": False}, limits=limits
    )
    if answer.get("status") != "ok":
        return ledger.append(_body(sub, "failed", [f"correctness run: {answer.get('reason', 'unknown')}"]))
    outputs = answer.get("outputs")
    if not isinstance(outputs, dict) or set(outputs) != set(child_inputs):
        return ledger.append(_body(sub, "rejected", ["correctness: output set does not match the inputs"]))
    problems = isolation.verify_outputs(inputs, {k: outputs[k] for k in inputs}, task.reference, task.output)
    if problems:
        return ledger.append(_body(sub, "rejected", [f"correctness: {len(problems)} hidden inputs differ"]))
    broken = metamorphic.violations(variants, outputs)
    if broken:
        return ledger.append(
            _body(
                sub,
                "rejected",
                [
                    f"metamorphic: {prop} property violated on {count} hidden inputs"
                    for prop, count in sorted(broken.items())
                ],
            )
        )
    transformed = {name: values for name, (_, _, values) in variants.items()}
    problems = isolation.verify_outputs(transformed, {k: outputs[k] for k in transformed}, task.reference, task.output)
    if problems:
        return ledger.append(_body(sub, "rejected", [f"correctness: {len(problems)} transformed inputs differ"]))
    if task.kind == "solve":
        body = _body(sub, "accepted", [])
        body["novel"] = ledger.is_novel(body)
        return ledger.append(body)
    if not measure:
        return ledger.append(_body(sub, "rejected", ["correct, benchmark not run"]))
    try:
        measurement = external_timing.measure(task.id, sub.source, limits=limits)
    except external_timing.TimingError as error:
        return ledger.append(_body(sub, "failed", [f"benchmark run: {error}"]))
    decision = benchmark.evaluate(measurement, task.no_regression_sets)
    summary = {k: decision[k] for k in ("min_median_ratio", "median_of_median_ratios", "max_noise", "worst_spread")}
    summary["sets"] = {
        name: {
            k: round(float(entry[k]), 5)
            for k in (
                "median_ratio",
                "ratio_spread",
                "win_rate",
                "noise",
                "baseline_median_seconds",
                "candidate_median_seconds",
            )
        }
        for name, entry in measurement["sets"].items()
    }
    summary["method"] = measurement.get("method")
    body = _body(sub, decision["verdict"], list(decision["reasons"]), False, {"benchmark": summary})
    body["novel"] = ledger.is_novel(body)
    return ledger.append(body)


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
