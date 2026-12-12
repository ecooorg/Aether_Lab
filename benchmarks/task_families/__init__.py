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
BY_NAME: dict[str, Task] = {task.name: task for task in TASKS}
