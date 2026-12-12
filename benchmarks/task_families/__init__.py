"""Small deterministic task families over lists of integers.

Each task has a reference function that acts only as the task checker: the learner sees input-output examples
and may query the checker for counterexamples (every query is counted). Families grow in difficulty:
``transform`` (single skill), ``aggregate`` (reduce to an int) and ``composition`` (needs earlier skills).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

Value = int | list[int]


@dataclass(frozen=True)
class Task:
    name: str
    family: str
    description: str
    out_type: str
    reference: Callable[[list[int]], Value]
    postconditions: tuple[str, ...] = ()
    prerequisites: tuple[str, ...] = ()

    def check(self, x: list[int]) -> Value:
        return self.reference(list(x))


def _span(xs: list[int]) -> int:
    return (max(xs) - min(xs)) if xs else 0


TASKS: tuple[Task, ...] = (
    Task("sorted_unique", "transform", "Sorted list of the distinct values.", "list",
         lambda xs: sorted(set(xs)), ("sorted_ascending", "no_duplicates", "subset_of_input")),
    Task("sum_even", "aggregate", "Sum of the even values.", "int", lambda xs: sum(v for v in xs if v % 2 == 0)),
    Task("value_span", "aggregate", "Largest value minus smallest value (0 for an empty list).", "int", _span),
    Task("count_above_2", "aggregate", "How many values are greater than 2.", "int", lambda xs: sum(1 for v in xs if v > 2)),
    Task("top3_desc", "transform", "The three largest values, largest first (fewer if the list is short).", "list",
         lambda xs: sorted(xs, reverse=True)[:3], ("sorted_descending", "length_at_most_3", "sublist_of_input")),
    Task("sum_top3_unique", "composition", "Sum of the three largest distinct values.", "int",
         lambda xs: sum(sorted(set(xs), reverse=True)[:3]), (), ("top3_desc",)),
)
# Held-out family (ACE-4), fixed before any result was seen and never used to tune the learner, planner or configuration
# of the demonstrator. No hard prerequisites, so every task is learnable from scratch; earlier skills can only help the search.
HELDOUT: tuple[Task, ...] = (
    Task("count_distinct", "heldout", "How many distinct values.", "int", lambda xs: len(set(xs))),
    Task("sum_negatives", "heldout", "Sum of the values below zero.", "int", lambda xs: sum(v for v in xs if v < 0)),
    Task("second_largest_distinct", "heldout", "Second largest distinct value (0 if there is none).", "int",
         lambda xs: (sorted(set(xs), reverse=True) + [0, 0])[1] if len(set(xs)) >= 2 else 0),
    Task("sum_top2_unique", "heldout", "Sum of the two largest distinct values.", "int",
         lambda xs: sum(sorted(set(xs), reverse=True)[:2])),
    Task("span_of_evens", "heldout", "Largest minus smallest even value (0 if there are none).", "int",
         lambda xs: _span([v for v in xs if v % 2 == 0])),
    Task("evens_desc", "heldout", "The even values, largest first, with repeats.", "list",
         lambda xs: sorted((v for v in xs if v % 2 == 0), reverse=True), ("sorted_descending", "sublist_of_input")),
)
# Fresh family (ACE-4 follow-up), fixed before any result was seen: tasks that share sub-steps (sign filters, parity filters, distinct,
# span) with skills of the demonstrator and the held-out family, to ask whether MORE THAN ONE earlier skill transfers.
FRESH: tuple[Task, ...] = (
    Task("count_negatives", "fresh", "How many values are below zero.", "int", lambda xs: sum(1 for v in xs if v < 0)),
    Task("sum_positives", "fresh", "Sum of the values above zero.", "int", lambda xs: sum(v for v in xs if v > 0)),
    Task("odds_asc", "fresh", "The odd values, smallest first, with repeats.", "list",
         lambda xs: sorted(v for v in xs if v % 2 != 0), ("sorted_ascending", "sublist_of_input")),
    Task("count_distinct_evens", "fresh", "How many distinct even values.", "int", lambda xs: len({v for v in xs if v % 2 == 0})),
    Task("sum_distinct_negatives", "fresh", "Sum of the distinct values below zero.", "int", lambda xs: sum({v for v in xs if v < 0})),
    Task("span_of_negatives", "fresh", "Largest minus smallest value below zero (0 if there are none).", "int",
         lambda xs: _span([v for v in xs if v < 0])),
)
# Second fresh family (fixed before any result): two tasks name a prerequisite skill (composition), four are plain variations of
# earlier skills. Prerequisites make the planner wait until the earlier skill is verified in the same run or the carried ledger.
FRESH2: tuple[Task, ...] = (
    Task("count_odd", "fresh2", "How many odd values.", "int", lambda xs: sum(1 for v in xs if v % 2 != 0)),
    Task("count_distinct_negatives", "fresh2", "How many distinct values below zero.", "int", lambda xs: len({v for v in xs if v < 0})),
    Task("evens_asc", "fresh2", "The even values, smallest first, with repeats.", "list",
         lambda xs: sorted(v for v in xs if v % 2 == 0), ("sorted_ascending", "sublist_of_input")),
    Task("sum_distinct_positives", "fresh2", "Sum of the distinct values above zero.", "int", lambda xs: sum({v for v in xs if v > 0}),
         (), ("sum_positives",)),
    Task("span_of_positives", "fresh2", "Largest minus smallest value above zero (0 if there are none).", "int",
         lambda xs: _span([v for v in xs if v > 0]), (), ("value_span",)),
    Task("sum_of_odds", "fresh2", "Sum of the odd values.", "int", lambda xs: sum(v for v in xs if v % 2 != 0)),
)
# Third fresh family (fixed before any result): three prerequisite tasks built on ledger skills, two plain variations and one hard
# task (`second_smallest_distinct`, the mirror of the held-out task that no run has learned) that may stay unlearned.
FRESH3: tuple[Task, ...] = (
    Task("count_even", "fresh3", "How many even values.", "int", lambda xs: sum(1 for v in xs if v % 2 == 0)),
    Task("odds_desc", "fresh3", "The odd values, largest first, with repeats.", "list",
         lambda xs: sorted((v for v in xs if v % 2 != 0), reverse=True), ("sorted_descending", "sublist_of_input")),
    Task("sum_distinct_odds", "fresh3", "Sum of the distinct odd values.", "int", lambda xs: sum({v for v in xs if v % 2 != 0}),
         (), ("sum_of_odds",)),
    Task("count_distinct_odds", "fresh3", "How many distinct odd values.", "int", lambda xs: len({v for v in xs if v % 2 != 0}),
         (), ("count_distinct",)),
    Task("span_of_odds", "fresh3", "Largest minus smallest odd value (0 if there are none).", "int",
         lambda xs: _span([v for v in xs if v % 2 != 0]), (), ("value_span",)),
    Task("second_smallest_distinct", "fresh3", "Second smallest distinct value (0 if there is none).", "int",
         lambda xs: (sorted(set(xs)) + [0, 0])[1] if len(set(xs)) >= 2 else 0),
)
# Fourth fresh family (B1 of the launch plan, fixed before any result): a ladder over absolute values. The run budget
# (`max_actions` 2 in `fresh_v4.json`) cannot cover it in one experiment, and each rung names the previous rung or a ledger skill as
# a prerequisite, so later conductor runs can only succeed with skills that earlier runs stored (experience changes the outcome).
FRESH4: tuple[Task, ...] = (
    Task("abs_sorted", "fresh4", "Absolute values, smallest first, with repeats.", "list",
         lambda xs: sorted(abs(v) for v in xs), ("sorted_ascending",)),
    Task("abs_top3", "fresh4", "The three largest absolute values, largest first.", "list",
         lambda xs: sorted((abs(v) for v in xs), reverse=True)[:3], ("sorted_descending", "length_at_most_3"), ("top3_desc",)),
    Task("abs_span", "fresh4", "Largest minus smallest absolute value (0 for an empty list).", "int",
         lambda xs: _span([abs(v) for v in xs]), (), ("value_span",)),
    Task("sum_abs_top3", "fresh4", "Sum of the three largest absolute values.", "int",
         lambda xs: sum(sorted((abs(v) for v in xs), reverse=True)[:3]), (), ("abs_top3",)),
    Task("sum_abs_top3_distinct", "fresh4", "Sum of the three largest distinct absolute values.", "int",
         lambda xs: sum(sorted({abs(v) for v in xs}, reverse=True)[:3]), (), ("sum_top3_unique",)),
    Task("abs_top3_span", "fresh4", "Largest minus smallest of the three largest absolute values.", "int",
         lambda xs: _span(sorted((abs(v) for v in xs), reverse=True)[:3]), (), ("abs_top3", "value_span")),
)
# Fifth fresh family (fixed before any result): a ladder over residues modulo 3, same shape as FRESH4 (`max_actions` 2 in
# `fresh_v5.json`); four tasks name a lower rung or a ledger skill as a prerequisite.
FRESH5: tuple[Task, ...] = (
    Task("mod3_values", "fresh5", "Each value modulo 3, in order.", "list", lambda xs: [v % 3 for v in xs]),
    Task("count_mod3_zero", "fresh5", "How many values are divisible by 3.", "int", lambda xs: sum(1 for v in xs if v % 3 == 0)),
    Task("sum_mod3", "fresh5", "Sum of the values modulo 3.", "int", lambda xs: sum(v % 3 for v in xs), (), ("mod3_values",)),
    Task("count_distinct_mod3", "fresh5", "How many distinct residues modulo 3.", "int", lambda xs: len({v % 3 for v in xs}),
         (), ("count_distinct",)),
    Task("top3_mod3_desc", "fresh5", "The three largest residues modulo 3, largest first.", "list",
         lambda xs: sorted((v % 3 for v in xs), reverse=True)[:3], ("sorted_descending", "length_at_most_3"), ("top3_desc",)),
    Task("sum_top3_mod3", "fresh5", "Sum of the three largest residues modulo 3.", "int",
         lambda xs: sum(sorted((v % 3 for v in xs), reverse=True)[:3]), (), ("top3_mod3_desc",)),
)


class _Registry(dict):
    """Named tasks plus the self-generated curriculum (``g<seed>_<index>``, see ``generated.py``), built on first use."""

    def __missing__(self, key: str) -> Task:
        from .generated import lookup

        task = lookup(key)
        if task is None:
            raise KeyError(key)
        self[key] = task
        return task

    def get(self, key, default=None):  # type: ignore[override]
        try:
            return self[key]
        except KeyError:
            return default

    def __contains__(self, key: object) -> bool:
        return self.get(key) is not None


BASE_BY_NAME: dict[str, Task] = {task.name: task for task in (*TASKS, *HELDOUT, *FRESH, *FRESH2, *FRESH3, *FRESH4, *FRESH5)}
BY_NAME: dict[str, Task] = _Registry(BASE_BY_NAME)
