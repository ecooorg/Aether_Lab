"""Counterexample search: edge cases first, then seeded random inputs, then greedy shrinking."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from ace.core.limits import LimitReached
from benchmarks.datasets import EDGE_CASES, draw_inputs

from .invariants import violated

Candidate = Callable[[list[int]], int | list[int]]
Checker = Callable[[list[int]], int | list[int]]


@dataclass(frozen=True)
class Counterexample:
    input: tuple[int, ...]
    expected: int | tuple[int, ...]
    actual: object
    reason: str


def _freeze(value: object) -> object:
    return tuple(value) if isinstance(value, list) else value


def tick(queries: list[int] | None, limit: int | None) -> None:
    """Count one checker call; refuse it (before it happens) when it would exceed ``limit``."""
    if queries is None:
        return
    if limit is not None and queries[0] + 1 > limit:
        raise LimitReached("oracle query limit")
    queries[0] += 1


def check_case(candidate: Candidate, checker: Checker, x: Sequence[int], postconditions: Sequence[str] = ()) -> Counterexample | None:
    from ace.program_learning.dsl import DslError

    expected = checker(list(x))
    try:
        actual = candidate(list(x))
    except DslError as error:
        return Counterexample(tuple(x), _freeze(expected), f"error:{type(error).__name__}", "execution error")  # type: ignore[arg-type]
    if actual != expected:
        return Counterexample(tuple(x), _freeze(expected), _freeze(actual), "output differs from the checker")  # type: ignore[arg-type]
    broken = violated(postconditions, x, actual)
    if broken:
        return Counterexample(tuple(x), _freeze(expected), _freeze(actual), "postcondition " + ",".join(broken))  # type: ignore[arg-type]
    return None


def shrink(candidate: Candidate, checker: Checker, found: Counterexample, postconditions: Sequence[str] = (),
           queries: list[int] | None = None, limit: int | None = None) -> Counterexample:
    """Greedily drop elements while the input still fails, giving the smallest readable counterexample."""
    current = found
    changed = True
    while changed and current.input:
        changed = False
        for index in range(len(current.input)):
            smaller = current.input[:index] + current.input[index + 1:]
            tick(queries, limit)
            again = check_case(candidate, checker, smaller, postconditions)
            if again is not None:
                current, changed = again, True
                break
    return current


def find(candidate: Candidate, checker: Checker, task_name: str, *, seed: int, count: int = 200,
         postconditions: Sequence[str] = (), queries: list[int] | None = None, limit: int | None = None) -> Counterexample | None:
    """First failing input among edge cases and ``count`` seeded random inputs (``queries[0]`` counts checker calls, never past ``limit``)."""
    inputs: list[Sequence[int]] = [list(case) for case in EDGE_CASES]
    inputs += draw_inputs(task_name, "search", seed, count)
    for x in inputs:
        tick(queries, limit)
        failure = check_case(candidate, checker, x, postconditions)
        if failure is not None:
            return shrink(candidate, checker, failure, postconditions, queries, limit)
    return None
