"""Acceptance policy: the only gate through which a candidate becomes a verified skill.

The policy is fixed in configuration before a run and is never relaxed by the run itself. It checks types,
resource bounds, the holdout split (unseen by synthesis and refinement) and an independent counterexample
search with its own seed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from typing import Any

from benchmarks.datasets import make_splits
from benchmarks.task_families import Task

from ace.program_learning.dsl import DslError, infer, signatures
from ace.program_learning.runner import Candidate

from .counterexamples import find, check_case
from .types import value_matches


@dataclass(frozen=True)
class AcceptancePolicy:
    min_holdout_size: int = 100
    min_holdout_accuracy: float = 1.0
    max_open_counterexamples: int = 0
    max_steps: int = 5_000
    search_count: int = 300

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AcceptanceDecision:
    accepted: bool
    reasons: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)


def decide(program_text: str, task: Task, policy: AcceptancePolicy, *, seed: int,
           skills: Mapping[str, Any] | None = None) -> AcceptanceDecision:
    reasons: list[str] = []
    metrics: dict[str, Any] = {}
    try:
        candidate = Candidate(program_text, skills)
        result_type = infer(candidate.program.body, dict(candidate.program.params), signatures(skills))
    except (DslError, KeyError) as error:
        return AcceptanceDecision(False, [f"program does not type-check: {error}"], metrics)
    if result_type != task.out_type:
        return AcceptanceDecision(False, [f"result type {result_type} != task type {task.out_type}"], metrics)

    splits = make_splits(task.name, seed, holdout=policy.min_holdout_size)
    holdout = [list(item) for item in splits.holdout]
    metrics["holdout_size"] = len(holdout)
    if len(holdout) < policy.min_holdout_size:
        reasons.append("holdout smaller than the policy requires")
    wrong = 0
    for x in holdout:
        failure = check_case(candidate, task.check, x, task.postconditions)
        if failure is not None:
            wrong += 1
        else:
            value = candidate(x)
            if not value_matches(task.out_type, value):
                wrong += 1
    accuracy = (len(holdout) - wrong) / len(holdout) if holdout else 0.0
    metrics["holdout_accuracy"] = accuracy
    if accuracy < policy.min_holdout_accuracy:
        reasons.append(f"holdout accuracy {accuracy:.3f} below {policy.min_holdout_accuracy}")

    found = find(candidate, task.check, task.name, seed=seed + 1000, count=policy.search_count,
                 postconditions=task.postconditions)
    metrics["open_counterexamples"] = 0 if found is None else 1
    if found is not None and policy.max_open_counterexamples == 0:
        reasons.append(f"independent search found a counterexample {list(found.input)}")

    metrics["max_steps"] = candidate.max_steps
    if candidate.max_steps > policy.max_steps:
        reasons.append(f"cost {candidate.max_steps} steps exceeds {policy.max_steps}")
    return AcceptanceDecision(not reasons, reasons, metrics)
