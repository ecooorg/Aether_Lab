"""Operationally defined utility terms and hard constraints.

``U(a) = ExpectedProgress + InformationGain + GrowthPotential - Cost - Risk`` with every term in [0, 1]:

- ExpectedProgress = P(success) x gap of the goal.
- InformationGain  = remaining uncertainty about P(success) for this task (scaled posterior variance) x gap.
- GrowthPotential  = 0.5 if verifying this task unlocks a composition task, +0.5 if this is a composition
  task whose prerequisite skills are already verified (a chance to show reuse).
- Cost             = action budget / largest allowed budget.
- Risk             = P(failure) x Cost (expected wasted budget).

The weights default to 1 and are NOT calibrated; the evaluation compares the planner with simple baselines.

``efe`` (expected free energy, after the owner's ACAW prototype, 2026-12-13) ranks by -G = pragmatic + epistemic value:
pragmatic = P(success) x gap - Cost (the expected outcome against the budget spent either way), epistemic = the exact
expected information gain of one more outcome (``expected_information_gain``) x gap. No growth term and no weights, so
the comparison isolates whether information-seeking by expected free energy chooses better than the utility sum.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from benchmarks.task_families import BY_NAME

from ace.core.goals import Goal
from ace.world_model import Constraint, WorldModel, check_all, expected_information_gain, information_gain_proxy
from ace.world_model.uncertainty import Beta

from .candidates import Action, dependents, known


@dataclass(frozen=True)
class UtilityWeights:
    progress: float = 1.0
    information: float = 1.0
    growth: float = 1.0
    cost: float = 1.0
    risk: float = 1.0


def action_context(action: Action, verified: set[str], max_budget: int, exhausted: dict[str, int] | None = None) -> dict[str, Any]:
    task = BY_NAME.get(action.task)
    return {"budget_candidates": action.budget_candidates, "task_known": task is not None, "max_budget": max_budget,
            "prerequisites_met": task is None or all(p in verified for p in task.prerequisites),
            "exhausted_budget": (exhausted or {}).get(action.task, 0)}


def reject(action: Action, constraints: list[Constraint], verified: set[str], max_budget: int,
           exhausted: dict[str, int] | None = None) -> list[str]:
    return check_all(constraints, action_context(action, verified, max_budget, exhausted))


def terms(action: Action, goal: Goal, world: WorldModel, verified: set[str], max_budget: int) -> dict[str, float]:
    task = BY_NAME[action.task]
    prediction = world.transitions.predict(task.name, task.family, action.key)
    posterior = Beta(*world.transitions.counts.get("task:" + task.name, {}).get(action.key, [0.0, 0.0]))
    growth = 0.5 * (1.0 if dependents(task.name) else 0.0) + 0.5 * (1.0 if task.prerequisites and all(p in verified for p in task.prerequisites) else 0.0)
    cost = action.budget_candidates / max_budget
    return {"expected_progress": prediction.p_success * goal.gap, "information_gain": information_gain_proxy(posterior) * goal.gap,
            "epistemic_value": expected_information_gain(posterior) * goal.gap,
            "growth_potential": growth, "cost": cost, "risk": (1.0 - prediction.p_success) * cost, "p_success": prediction.p_success}


def utility(t: dict[str, float], w: UtilityWeights = UtilityWeights()) -> float:
    return (w.progress * t["expected_progress"] + w.information * t["information_gain"] + w.growth * t["growth_potential"]
            - w.cost * t["cost"] - w.risk * t["risk"])


def negative_free_energy(t: dict[str, float], w: UtilityWeights = UtilityWeights()) -> float:
    """-G for the ``efe`` planner: pragmatic value plus epistemic value (weights are ignored)."""
    return t["expected_progress"] - t["cost"] + t["epistemic_value"]


SCORES = {"utility": utility, "efe": negative_free_energy}

__all__ = ["SCORES", "UtilityWeights", "action_context", "known", "negative_free_energy", "reject", "terms", "utility"]
