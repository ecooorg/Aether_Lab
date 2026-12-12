"""Beam search over short action sequences. Hard constraints are applied before any ranking."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ace.core.goals import Goal
from ace.world_model import Constraint, WorldModel

from .candidates import Action
from collections.abc import Callable

from .utility import UtilityWeights, reject, terms, utility

DISCOUNT = 0.8
MAX_CONSIDERED = 8  # alternatives kept in the explanation and the action record


@dataclass
class Plan:
    actions: list[Action]
    value: float
    explanation: dict[str, Any] = field(default_factory=dict)


def plan(actions: list[Action], goals: list[Goal], world: WorldModel, verified: set[str], constraints: list[Constraint],
         *, depth: int, width: int, max_budget: int, weights: UtilityWeights = UtilityWeights(),
         score: Callable[[dict[str, float], UtilityWeights], float] = utility) -> Plan | None:
    """Best sequence of at most ``depth`` actions on distinct tasks. Returns None if no action is permitted."""
    goal_for = {goal.target: goal for goal in goals}
    exhausted = {key[len("exhausted:"):]: int(fact.value) for key, fact in world.state.facts.items() if key.startswith("exhausted:")}
    rejected: dict[str, list[str]] = {}
    allowed = []
    for action in actions:
        broken = reject(action, constraints, verified, max_budget, exhausted)
        if broken:
            rejected[action.key] = broken
        else:
            allowed.append(action)
    if not allowed:
        return None

    # a beam entry: (value, chosen actions, verified set assumed after the chosen actions, first-step terms)
    beam: list[tuple[float, list[Action], set[str], dict[str, float]]] = [(0.0, [], set(verified), {})]
    considered: dict[str, float] = {}  # first-step score of every permitted action: why the winner won (ACAW idea, 2026-12-13)
    for step in range(depth):
        grown = []
        for value, chosen, assumed, first in beam:
            used = {a.task for a in chosen}
            options = [a for a in allowed if a.task not in used and a.task in goal_for]
            # prerequisites are re-checked against the assumed state of this branch
            options = [a for a in options if not reject(a, constraints, assumed, max_budget, exhausted)]
            for action in options:
                t = terms(action, goal_for[action.task], world, assumed, max_budget)
                gain = score(t, weights) * (DISCOUNT ** step)
                if step == 0:
                    considered[action.key] = round(gain, 4)
                after = set(assumed) | ({action.task} if t["p_success"] >= 0.5 else set())
                grown.append((value + gain, chosen + [action], after, first or t))
        if not grown:
            break
        grown.sort(key=lambda item: (-item[0], [a.key for a in item[1]]))
        beam = grown[:width]
    value, chosen, _assumed, first = beam[0]
    if not chosen:
        return None
    return Plan(chosen, value, {"first_action": chosen[0].key, "terms": first, "rejected": rejected,
                                "weights": "uncalibrated defaults" if weights == UtilityWeights() else "configured", "sequence": [a.key for a in chosen],
                                "considered": dict(sorted(considered.items(), key=lambda kv: (-kv[1], kv[0]))[:MAX_CONSIDERED])})
