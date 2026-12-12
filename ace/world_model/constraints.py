"""Named constraints that must hold before an action may be considered."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Predicate = Callable[[dict[str, Any]], bool]


@dataclass(frozen=True)
class Constraint:
    name: str
    description: str
    holds: Predicate


def check_all(constraints: list[Constraint], context: dict[str, Any]) -> list[str]:
    """Names of violated constraints. A predicate that raises counts as violated (fail closed)."""
    violated = []
    for constraint in constraints:
        try:
            ok = constraint.holds(context)
        except Exception:  # noqa: BLE001 - fail closed on any predicate error
            ok = False
        if not ok:
            violated.append(constraint.name)
    return violated


def default_constraints(max_budget: int) -> list[Constraint]:
    return [
        Constraint("budget_within_limit", "Action budget must not exceed the run limit.",
                   lambda c: 0 < c["budget_candidates"] <= max_budget),
        Constraint("known_task", "Only tasks of the approved task space may be attempted.", lambda c: c["task_known"] is True),
        Constraint("no_repeat_of_exhausted_budget", "A task whose search budget was exhausted is retried only with a larger budget.",
                   lambda c: c["budget_candidates"] > c["exhausted_budget"]),
        Constraint("prerequisites_verified", "Composition tasks need their prerequisite skills verified.",
                   lambda c: c["prerequisites_met"] is True),
    ]
