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
        return max(sum(values[i : i + k]) for i in range(len(values) - k + 1))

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
        return sum(1 for i in range(len(values)) for j in range(i, len(values)) if sum(values[i : j + 1]) == target)

    return reference


def _zigzag(d: int) -> Reference:
    def reference(values: list[int]) -> int:
        up: list[int] = []
        down: list[int] = []
        for i, value in enumerate(values):
            up.append(1 + max((down[j] for j in range(i) if value - values[j] >= d), default=0))
            down.append(1 + max((up[j] for j in range(i) if values[j] - value >= d), default=0))
        return max(up + down, default=0)

    return reference


def _drops_by(d: int) -> Reference:
    def reference(values: list[int]) -> int:
        return sum(1 for i in range(len(values)) for j in range(i + 1, len(values)) if values[i] - values[j] >= d)

    return reference


def _balanced_mod(m: int) -> Reference:
    def reference(values: list[int]) -> int:
        best = 0
        for i in range(len(values)):
            balance = 0
            for j in range(i, len(values)):
                balance += 1 if values[j] % m == 0 else -1
                if balance == 0:
                    best = max(best, j - i + 1)
        return best

    return reference


def _distinct_windows(k: int) -> Reference:
    def reference(values: list[int]) -> int:
        return sum(1 for i in range(len(values) - k + 1) if len(set(values[i : i + k])) == k)

    return reference


def _longest_sum_at_most(t: int) -> Reference:
    def reference(values: list[int]) -> int:
        best = 0
        for i in range(len(values)):
            total = 0
            for j in range(i, len(values)):
                total += values[j]
                if total <= t:
                    best = max(best, j - i + 1)
        return best

    return reference


def _widest_rise(k: int) -> Reference:
    def reference(values: list[int]) -> int:
        best = 0
        for i in range(len(values)):
            for j in range(i + 1, len(values)):
                if values[j] - values[i] == k:
                    best = max(best, j - i)
        return best

    return reference


def _triples_to(t: int) -> Reference:
    def reference(values: list[int]) -> int:
        n = len(values)
        return sum(
            1
            for i in range(n)
            for j in range(i + 1, n)
            for k in range(j + 1, n)
            if values[i] + values[j] + values[k] == t
        )

    return reference


def _local_peaks(d: int) -> Reference:
    def reference(values: list[int]) -> int:
        count = 0
        for i, value in enumerate(values):
            around = values[max(0, i - d) : i] + values[i + 1 : i + 1 + d]
            if around and all(value > other for other in around):
                count += 1
        return count

    return reference


FAMILIES: tuple[
    tuple[str, Callable[[int], str], str, Callable[[int], Reference], tuple[int, ...], Callable[[int, int], Inputs]],
    ...,
] = (
    (
        "window_max_sum",
        lambda k: f"Largest sum of {k} consecutive values; 0 if the list has fewer than {k} values.",
        "int",
        _window_max_sum,
        (2, 3, 5, 8),
        lambda p, level: _lists(-20, 20, 20 + 20 * level),
    ),
    (
        "kth_distinct",
        lambda k: f"The {k}-th smallest distinct value; 0 if there are fewer than {k} distinct values.",
        "int",
        _kth_distinct,
        (1, 2, 3, 5),
        lambda p, level: _lists(-10, 10, 10 + 15 * level),
    ),
    (
        "pairs_summing",
        lambda t: f"Number of index pairs i < j with values[i] + values[j] == {t}.",
        "int",
        _pairs_to,
        (0, 5, -3, 11),
        lambda p, level: _lists(-8, 12, 10 + 15 * level),
    ),
    (
        "mod_run",
        lambda m: (
            f"Length of the longest contiguous run whose values have the same remainder modulo {m} "
            "(Python %); 0 for an empty list."
        ),
        "int",
        _mod_run,
        (2, 3, 4, 7),
        lambda p, level: _lists(-30, 30, 20 + 20 * level),
    ),
    # 0.11.3: C5.1 showed 21 of 22 tasks solved by every participant; these two need dynamic programming and
    # prefix sums, which a call-chain search over builtins cannot reach.
    (
        "lis_gap",
        lambda d: (
            f"Length of the longest subsequence whose consecutive chosen values each rise by at least "
            f"{d}; 0 for an empty list."
        ),
        "int",
        _lis_gap,
        (2, 3, 5, 8),
        lambda p, level: _lists(-15, 30, 12 + 12 * level),
    ),
    (
        "subarrays_to",
        lambda t: f"Number of non-empty contiguous subarrays whose sum equals {t}.",
        "int",
        _subarrays_to,
        (0, 5, -4, 10),
        lambda p, level: _lists(-6, 8, 10 + 15 * level),
    ),
    # 0.11.13: every participant had solved all 24 generated levels (Genesis 38 of 38 tasks on 2026-12-18), so the
    # lab ran dry. Four more families need alternating DP, pair counting, prefix balances and sliding windows.
    (
        "zigzag",
        lambda d: (
            f"Length of the longest subsequence whose consecutive chosen values alternate between rising "
            f"and falling, each step changing by at least {d}; 0 for an empty list."
        ),
        "int",
        _zigzag,
        (1, 2, 3, 5),
        lambda p, level: _lists(-15, 15, 12 + 12 * level),
    ),
    (
        "drops_by",
        lambda d: f"Number of index pairs i < j with values[i] - values[j] >= {d}.",
        "int",
        _drops_by,
        (1, 3, 6, 10),
        lambda p, level: _lists(-12, 12, 10 + 15 * level),
    ),
    (
        "balanced_mod",
        lambda m: (
            f"Length of the longest contiguous subarray with as many values divisible by {m} "
            f"(Python %) as values not divisible by {m}; 0 if there is none."
        ),
        "int",
        _balanced_mod,
        (2, 3, 4, 5),
        lambda p, level: _lists(-20, 20, 12 + 14 * level),
    ),
    (
        "distinct_windows",
        lambda k: (
            f"Number of runs of {k} consecutive values that are all different; 0 if the list has fewer than {k} values."
        ),
        "int",
        _distinct_windows,
        (2, 3, 4, 6),
        lambda p, level: _lists(-6, 6, 10 + 15 * level),
    ),
    # 0.13.8: Genesis had solved all 46 solve tasks (22 hours without a judged record, flow alert 2026-12-20). Four
    # more families: sums bounded from above, a first/last index span, triple counting and windowed local maxima.
    (
        "longest_sum_at_most",
        lambda t: f"Length of the longest non-empty contiguous subarray whose sum is at most {t}; 0 if there is none.",
        "int",
        _longest_sum_at_most,
        (0, 5, 12, 25),
        lambda p, level: _lists(-10, 12, 12 + 14 * level),
    ),
    (
        "widest_rise",
        lambda k: f"Largest j - i over index pairs i < j with values[j] - values[i] == {k}; 0 if there is none.",
        "int",
        _widest_rise,
        (1, 3, 5, 9),
        lambda p, level: _lists(-12, 12, 12 + 14 * level),
    ),
    (
        "triples_summing",
        lambda t: f"Number of index triples i < j < k with values[i] + values[j] + values[k] == {t}.",
        "int",
        _triples_to,
        (0, 6, -5, 13),
        lambda p, level: _lists(-6, 8, 8 + 9 * level),
    ),
    (
        "local_peaks",
        lambda d: (
            f"Number of indices whose value is strictly greater than every other value within "
            f"{d} positions on either side (clipped at the ends); a one-element list has none."
        ),
        "int",
        _local_peaks,
        (1, 2, 3, 5),
        lambda p, level: _lists(-20, 20, 12 + 14 * level),
    ),
)


from . import generated, varied  # noqa: E402  (after FAMILIES: both are appended to it)

FAMILIES = FAMILIES + varied.FAMILIES + generated.families()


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
    accepted = {
        r["task"]["id"]
        for r in records
        if r.get("verdict") == "accepted" and ("project" not in r or record_class(r) != "control")
    }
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
