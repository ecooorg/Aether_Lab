"""Scoring: accuracy on an unseen evaluation split and the aggregate metrics defined in docs/ACE_BENCHMARKS.md."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from benchmarks.datasets import make_splits
from benchmarks.task_families import Task

from ace.world_model.uncertainty import brier


def accuracy(task: Task, predictor: Callable[[list[int]], Any] | None, seed: int, size: int = 200) -> float:
    """Exact-match accuracy on the evaluation split (own seed range, disjoint from train, validation and acceptance holdout)."""
    if predictor is None:
        return 0.0
    inputs = [list(x) for x in make_splits(task.name, 90_000 + seed, train=1, validation=1, holdout=size).holdout]
    correct = 0
    for x in inputs:
        try:
            if predictor(list(x)) == task.check(list(x)):
                correct += 1
        except Exception:  # noqa: BLE001 - a failing predictor is simply wrong
            pass
    return correct / len(inputs)


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def summarize(per_seed: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate raw per-seed results of one system. Raw values stay in the report next to the aggregates."""
    tasks = sorted({t for run in per_seed for t in run["accuracy"]})
    solved = [[1.0 if run["accuracy"].get(t, 0.0) == 1.0 else 0.0 for t in tasks] for run in per_seed]
    accepted = sum(run.get("accepted", 0) for run in per_seed)
    false_accepted = sum(run.get("false_accepted", 0) for run in per_seed)
    learned = sum(run.get("learned", 0) for run in per_seed)
    return {
        "task_success_rate": mean([mean(row) for row in solved]),
        "mean_accuracy": mean([mean(list(run["accuracy"].values())) for run in per_seed]),
        "examples_per_skill": (sum(run.get("oracle_queries", 0) for run in per_seed) / learned) if learned else None,
        "skill_reuse_rate": (sum(run.get("reused", 0) for run in per_seed) / learned) if learned else None,
        "counterexamples_per_skill": (sum(run.get("counterexamples", 0) for run in per_seed) / learned) if learned else None,
        "false_acceptance_rate": (false_accepted / accepted) if accepted else None,
        "prediction_brier": mean([run["brier"] for run in per_seed if run.get("brier") is not None]) if any(run.get("brier") is not None for run in per_seed) else None,
        "candidates_per_run": mean([run.get("candidates", 0) for run in per_seed]),
        "seeds": len(per_seed),
    }


def brier_of(records: list[dict[str, Any]]) -> float | None:
    pairs = [(r["predicted"], r["success"]) for r in records]
    return brier(pairs) if pairs else None
