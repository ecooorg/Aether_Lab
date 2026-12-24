"""Task families with structures of their own (2026-12-24).

``generated.py`` never runs dry, but all its families are one operation over one predicate, so a generator that knows
those two parts solves every one without a new idea. Each family here needs a different kind of step: state with
limits, overlapping intervals, a greedy choice, a window with a count, a look back, removal from a circle, a queue.
References are the plainest version of the description, not the fastest.
"""

from __future__ import annotations

import random
from collections.abc import Callable

Reference = Callable[[list[int]], object]


def _clamped_total(m: int) -> Reference:
    def reference(values: list[int]) -> int:
        total = 0
        for value in values:
            total = min(m, max(0, total + value))
        return total

    return reference


def _covered(m: int) -> Reference:
    return lambda values: len({x for value in values for x in range(value, value + m)})


def _spaced_choice(d: int) -> Reference:
    def reference(values: list[int]) -> int:
        chosen: list[int] = []
        for value in sorted(values):
            if not chosen or value - chosen[-1] >= d:
                chosen.append(value)
        return len(chosen)

    return reference


def _slices(values: list[int]) -> list[list[int]]:
    return [values[i:j] for i in range(len(values)) for j in range(i + 1, len(values) + 1)]


def _few_distinct(k: int) -> Reference:
    return lambda values: max((len(part) for part in _slices(values) if len(set(part)) <= k), default=0)


def _narrow_slices(d: int) -> Reference:
    return lambda values: sum(1 for part in _slices(values) if max(part) - min(part) <= d)


def _look_back(d: int) -> Reference:
    def reference(values: list[int]) -> int:
        total = 0
        for i, value in enumerate(values):
            earlier = [j for j in range(i) if value - values[j] >= d]
            total += i - earlier[-1] if earlier else 0
        return total

    return reference


def _last_left(k: int) -> Reference:
    def reference(values: list[int]) -> int:
        circle, position = list(values), 0
        while len(circle) > 1:
            position = (position + k - 1) % len(circle)
            circle.pop(position)
        return circle[0] if circle else 0

    return reference


def _queue_peak(m: int) -> Reference:
    def reference(values: list[int]) -> int:
        waiting = peak = 0
        for value in values:
            waiting = max(0, waiting + abs(value) - m)
            peak = max(peak, waiting)
        return peak

    return reference


def _inputs(low: int, high: int, start: int, step: int) -> Callable[[int, int], Callable[[random.Random], list[int]]]:
    return lambda _param, level: (
        lambda rng: [rng.randint(low, high) for _ in range(rng.randint(0, start + step * level))]
    )


FAMILIES = (
    (
        "clamped_total",
        lambda m: (
            f"Start with 0 and add the values in order; after every addition a total below 0 becomes 0 and a total "
            f"above {m} becomes {m}. The final total."
        ),
        "int",
        _clamped_total,
        (5, 9, 14, 25),
        _inputs(-9, 10, 10, 12),
    ),
    (
        "covered_points",
        lambda m: f"Number of different integers x for which some value v satisfies v <= x < v + {m}.",
        "int",
        _covered,
        (2, 3, 5, 8),
        _inputs(-30, 30, 10, 12),
    ),
    (
        "spaced_choice",
        lambda d: f"Largest number of values that can be chosen so that any two chosen values differ by at least {d}.",
        "int",
        _spaced_choice,
        (2, 3, 5, 9),
        _inputs(-25, 25, 10, 12),
    ),
    (
        "few_distinct",
        lambda k: (
            f"Length of the longest contiguous subarray with at most {k} different "
            f"value{'' if k == 1 else 's'}; 0 for an empty list."
        ),
        "int",
        _few_distinct,
        (1, 2, 3, 5),
        _inputs(-3, 4, 10, 10),
    ),
    (
        "narrow_slices",
        lambda d: f"Number of non-empty contiguous subarrays whose largest value minus smallest value is at most {d}.",
        "int",
        _narrow_slices,
        (2, 4, 7, 12),
        _inputs(-10, 10, 10, 10),
    ),
    (
        "look_back",
        lambda d: (
            f"For every index i take the nearest earlier index j with values[i] - values[j] >= {d} and add i - j; "
            "indices without such a j add 0. The sum."
        ),
        "int",
        _look_back,
        (1, 3, 5, 8),
        _inputs(-12, 12, 10, 12),
    ),
    (
        "last_left",
        lambda k: (
            f"The values stand in a circle. Counting starts at the first value; every {k}-th value counted is removed "
            "and counting goes on with the value after it. The last value left; 0 for an empty list."
        ),
        "int",
        _last_left,
        (2, 3, 4, 7),
        _inputs(-40, 40, 8, 10),
    ),
    (
        "queue_peak",
        lambda m: (
            f"In every step abs(value) jobs join a queue and then up to {m} jobs leave it. The largest number of jobs "
            "left in the queue after any step; 0 for an empty list."
        ),
        "int",
        _queue_peak,
        (5, 8, 11, 15),
        _inputs(-20, 20, 10, 12),
    ),
)
