"""Task generator (0.7.0): parametrised solve-task families with a difficulty ladder.

Each family has four levels; level 0 is open from the start and level n+1 opens once any project has an accepted
candidate on level n. So the lab grows new, harder tasks exactly where the current ones are being solved, instead of
running dry as the fixed set saturates. Levels differ in their parameter and input sizes; every level has its own
independent reference and hidden-input generator.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

Reference = Callable[[list[int]], object]
Inputs = Callable[[random.Random], list[int]]


@dataclass(frozen=True)
class Level:
    task_id: str
    family: str
    level: int
    description: str
    output: str
    reference: Reference
    inputs: Inputs


def _lists(low: int, high: int, longest: int) -> Inputs:
    return lambda rng: [rng.randint(low, high) for _ in range(rng.randint(0, longest))]


def _window_max_sum(k: int) -> Reference:
    def reference(values: list[int]) -> int:
        if len(values) < k:
            return 0
        return max(sum(values[i:i + k]) for i in range(len(values) - k + 1))
    return reference


def _kth_distinct(k: int) -> Reference:
    def reference(values: list[int]) -> int:
        distinct = sorted(set(values))
        return distinct[k - 1] if len(distinct) >= k else 0
    return reference


def _pairs_to(target: int) -> Reference:
    def reference(values: list[int]) -> int:
        return sum(1 for i in range(len(values)) for j in range(i + 1, len(values)) if values[i] + values[j] == target)
    return reference


def _mod_run(m: int) -> Reference:
    def reference(values: list[int]) -> int:
        best = run = 0
        for index, value in enumerate(values):
            run = run + 1 if index and value % m == values[index - 1] % m else 1
            best = max(best, run)
        return best
    return reference


def _lis_gap(d: int) -> Reference:
    def reference(values: list[int]) -> int:
        best: list[int] = []
        for i, value in enumerate(values):
            best.append(1 + max((best[j] for j in range(i) if value - values[j] >= d), default=0))
        return max(best, default=0)
    return reference


def _subarrays_to(target: int) -> Reference:
    def reference(values: list[int]) -> int:
        return sum(1 for i in range(len(values)) for j in range(i, len(values)) if sum(values[i:j + 1]) == target)
    return reference


FAMILIES: tuple[tuple[str, Callable[[int], str], str, Callable[[int], Reference], tuple[int, ...],
                      Callable[[int, int], Inputs]], ...] = (
    ("window_max_sum", lambda k: f"Largest sum of {k} consecutive values; 0 if the list has fewer than {k} values.",
     "int", _window_max_sum, (2, 3, 5, 8), lambda p, level: _lists(-20, 20, 20 + 20 * level)),
    ("kth_distinct", lambda k: f"The {k}-th smallest distinct value; 0 if there are fewer than {k} distinct values.",
     "int", _kth_distinct, (1, 2, 3, 5), lambda p, level: _lists(-10, 10, 10 + 15 * level)),
    ("pairs_summing", lambda t: f"Number of index pairs i < j with values[i] + values[j] == {t}.",
     "int", _pairs_to, (0, 5, -3, 11), lambda p, level: _lists(-8, 12, 10 + 15 * level)),
    ("mod_run", lambda m: f"Length of the longest contiguous run whose values have the same remainder modulo {m} "
                          "(Python %); 0 for an empty list.",
     "int", _mod_run, (2, 3, 4, 7), lambda p, level: _lists(-30, 30, 20 + 20 * level)),
    # 0.11.3: C5.1 showed 21 of 22 tasks solved by every participant; these two need dynamic programming and
    # prefix sums, which a call-chain search over builtins cannot reach.
    ("lis_gap", lambda d: f"Length of the longest subsequence whose consecutive chosen values each rise by at least "
                          f"{d}; 0 for an empty list.",
     "int", _lis_gap, (2, 3, 5, 8), lambda p, level: _lists(-15, 30, 12 + 12 * level)),
    ("subarrays_to", lambda t: f"Number of non-empty contiguous subarrays whose sum equals {t}.",
     "int", _subarrays_to, (0, 5, -4, 10), lambda p, level: _lists(-6, 8, 10 + 15 * level)),
)


def levels() -> list[Level]:
    out = []
    for family, describe, output, make, params, inputs in FAMILIES:
        for level, param in enumerate(params):
            task_id = f"{family}_l{level}"
            out.append(Level(task_id, family, level, describe(param), output, make(param), inputs(param, level)))
    return out


def unlocked(records: Iterable[dict[str, Any]]) -> set[str]:
    """Ids of the generated tasks that are open: level 0 always, level n+1 after any non-control acceptance on
    level n."""
    from .evidence import record_class

    # a control (reference solution) never opens a level (audit 2026-12-14)
    accepted = {r["task"]["id"] for r in records if r.get("verdict") == "accepted"
                and ("project" not in r or record_class(r) != "control")}
    open_ids = set()
    for family, *_ in FAMILIES:
        level = 0
        while True:
            task_id = f"{family}_l{level}"
            if not any(item.task_id == task_id for item in levels()):
                break
            open_ids.add(task_id)
            if task_id not in accepted:
                break
            level += 1
    return open_ids
