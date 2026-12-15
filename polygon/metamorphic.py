"""Metamorphic checks (0.10.0): properties a task's answer must keep when its input is transformed.

A property is declared only where the task's own contract implies it, and a test checks that the independent reference
satisfies it, so a correct candidate can never fail one. The evaluator runs the transformed inputs in the same isolated
child as the hidden inputs and compares the candidate's answers with its own answers on the originals: a candidate that
passes the reference on the hidden inputs but answers a shuffled, doubled or reversed copy differently is rejected with
the property named. Declarations live here, outside ``tasks.Task``, so task digests do not change.

- permutation: the answer does not depend on the order of the values;
- duplication: the answer is the same for ``values + values`` (only where repeating every value changes nothing);
- reversal: the answer is the same for the reversed list (declared only where permutation does not hold).
"""

from __future__ import annotations

import random
from collections.abc import Callable

TRANSFORMS: dict[str, Callable[[list[int], random.Random], list[int]]] = {
    "permutation": lambda values, rng: rng.sample(values, len(values)),
    "duplication": lambda values, rng: values + values,
    "reversal": lambda values, rng: values[::-1],
}

_ORDER_FREE = ("unique_sorted", "count_distinct", "duplicates_sorted", "singles_sorted", "count_repeated")
_SET_LIKE = ("unique_sorted", "count_distinct", "dedupe_stable")

PROPERTIES: dict[str, tuple[str, ...]] = {
    **{task: ("permutation",) for task in _ORDER_FREE},
    **{f"kth_distinct_l{level}": ("permutation", "duplication") for level in range(4)},
    **{f"pairs_summing_l{level}": ("permutation",) for level in range(4)},
    **{f"window_max_sum_l{level}": ("reversal",) for level in range(4)},
    **{f"mod_run_l{level}": ("reversal",) for level in range(4)},
    "max_subarray_sum": ("reversal",),
}
for _task in _SET_LIKE:
    PROPERTIES[_task] = tuple(dict.fromkeys((*PROPERTIES.get(_task, ()), "duplication")))

MAX_SOURCES = 24  # transformed copies of at most this many hidden inputs per property


def properties(task_id: str) -> tuple[str, ...]:
    return PROPERTIES.get(task_id, ())


def variants(task_id: str, inputs: dict[str, list[int]], seed: int) -> dict[str, tuple[str, str, list[int]]]:
    """Transformed copies of the hidden inputs: name -> (property, original input name, transformed values)."""
    out: dict[str, tuple[str, str, list[int]]] = {}
    names = [name for name, values in inputs.items() if len(values) > 1][:MAX_SOURCES]
    for prop in properties(task_id):
        rng = random.Random(f"{seed}:{task_id}:{prop}")
        for name in names:
            out[f"m_{prop}_{name}"] = (prop, name, TRANSFORMS[prop](list(inputs[name]), rng))
    return out


def violations(variant_map: dict[str, tuple[str, str, list[int]]], outputs: dict[str, object]) -> dict[str, int]:
    """Per property, how many transformed inputs the candidate answered differently from the original."""
    counts: dict[str, int] = {}
    for name, (prop, original, _values) in variant_map.items():
        if outputs.get(name) != outputs.get(original):
            counts[prop] = counts.get(prop, 0) + 1
    return counts
