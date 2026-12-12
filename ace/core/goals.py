"""Goals derived from measurable gaps, never from free-form wishes."""

from __future__ import annotations

from dataclasses import dataclass

from benchmarks.task_families import TASKS

from ace.skill_library import SkillRegistry


@dataclass(frozen=True)
class Goal:
    goal_id: str
    kind: str  # "learn_task"
    target: str
    gap: float  # 0..1, how far the current library is from solving the task
    reason: str


def generate_goals(registry: SkillRegistry, task_names: list[str]) -> list[Goal]:
    goals: list[Goal] = []
    by_name = {task.name: task for task in TASKS}
    for name in task_names:
        if name not in by_name:
            continue
        skill = registry.get(name)
        if skill is None or skill.status != "verified":
            goals.append(Goal(f"learn:{name}", "learn_task", name, 1.0, "no verified skill"))
        elif skill.holdout.get("accuracy", 1.0) < 1.0:
            goals.append(Goal(f"learn:{name}", "learn_task", name, 1.0 - skill.holdout["accuracy"], "holdout accuracy below 1"))
    return goals
