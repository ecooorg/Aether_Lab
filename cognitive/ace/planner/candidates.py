"""Candidate actions: learn one task of the approved task space at a given search budget."""

from __future__ import annotations

from dataclasses import dataclass

from benchmarks.task_families import BY_NAME, TASKS, Task

from ace.core.goals import Goal


@dataclass(frozen=True)
class Action:
    kind: str  # "learn"
    task: str
    tier: str  # "small" | "large"
    budget_candidates: int

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.task}:{self.tier}"


def generate(goals: list[Goal], budgets: dict[str, int]) -> list[Action]:
    """One action per (goal, budget tier). Unknown tasks are still generated so constraints can reject them."""
    return [Action("learn", goal.target, tier, int(budgets[tier])) for goal in goals for tier in sorted(budgets)]


def dependents(task: str) -> list[Task]:
    return [other for other in TASKS if task in other.prerequisites]


def known(task: str) -> bool:
    return task in BY_NAME
