"""Counterexample-guided inductive synthesis.

Loop: synthesize the smallest program matching the current examples, look for a counterexample (training pool,
edge cases, seeded random search), add the shrunk counterexample to the specification, repeat. The task checker
is queried only to label examples and to find counterexamples; every query is counted.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from benchmarks.datasets import make_splits
from benchmarks.task_families import Task

from ace.core.limits import Budget, LimitReached
from ace.verification.counterexamples import Counterexample, find, check_case

from .dsl import DslError, to_text
from .refinement import refine
from .runner import Candidate
from .synthesizer import synthesize


@dataclass(frozen=True)
class LearnConfig:
    initial_examples: int = 3
    max_iterations: int = 12
    max_size: int = 9
    seed: int = 0
    refine: bool = True
    search_count: int = 200


@dataclass
class CegisResult:
    status: str  # converged | synthesis_failed | budget | max_iterations | single_shot
    program: str | None
    iterations: int
    examples: list[tuple[list[int], Any]] = field(default_factory=list)
    counterexamples: list[Counterexample] = field(default_factory=list)
    candidates: int = 0
    oracle_queries: int = 0


def learn(task: Task, budget: Budget, config: LearnConfig = LearnConfig(), skills: Mapping[str, Any] | None = None) -> CegisResult:
    splits = make_splits(task.name, config.seed)
    pool = [list(item) for item in splits.train]
    queries = [0]

    def label(x: list[int]) -> tuple[list[int], Any]:
        queries[0] += 1
        return (list(x), task.check(list(x)))

    examples = [label(x) for x in pool[: config.initial_examples]]
    counterexamples: list[Counterexample] = []
    last_program: str | None = None
    status = "max_iterations"
    iterations = 0
    start_candidates = budget.candidates
    try:
        for iterations in range(1, config.max_iterations + 1):  # noqa: B007 - read after the loop
            budget.check_time()
            if queries[0] >= budget.limits.max_oracle_queries:  # checked once per iteration, so a single iteration may overshoot
                raise LimitReached("oracle query limit")
            found = synthesize(examples, skills=skills, max_size=config.max_size, budget=budget)
            if found.expr is None:
                status = "budget" if found.status == "budget" else "synthesis_failed"
                break
            last_program = to_text(found.expr)
            if not config.refine:
                status = "single_shot"
                break
            candidate = Candidate(last_program, skills)
            counter: Counterexample | None = None
            for x in pool:
                queries[0] += 1
                counter = check_case(candidate, task.check, x, task.postconditions)
                if counter is not None:
                    break
            if counter is None:
                counter = find(candidate, task.check, task.name, seed=config.seed + 500,
                               count=config.search_count, postconditions=task.postconditions, queries=queries)
            else:
                from ace.verification.counterexamples import shrink
                counter = shrink(candidate, task.check, counter, task.postconditions)
            if counter is None:
                status = "converged"
                break
            counterexamples.append(counter)
            examples = refine(examples, counter)
        else:
            status = "max_iterations"
    except LimitReached:
        status = "budget"
    except DslError:
        status = "synthesis_failed"
    budget.oracle_queries += queries[0]
    program = last_program if status in {"converged", "single_shot"} else None
    return CegisResult(status, program, iterations, examples, counterexamples, budget.candidates - start_candidates, queries[0])
