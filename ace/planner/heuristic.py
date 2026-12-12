"""Fixed-rule planners used as baselines for the utility planner (ACE-3). They apply the same hard constraints.

``cheapest_first``: goals in their configured order, the smallest permitted budget for the first goal that has an action.
``largest_first``: goals in their configured order, the largest permitted budget (spends more, fails less often).
Neither uses the world model, so any advantage of the utility planner comes from prediction and ordering, not from safety.
"""

from __future__ import annotations

from ace.core.goals import Goal
from ace.world_model import Constraint

from .bounded_search import Plan
from .candidates import Action
from .utility import reject

POLICIES = ("cheapest_first", "largest_first")


def heuristic_plan(policy: str, actions: list[Action], goals: list[Goal], verified: set[str], constraints: list[Constraint],
                   *, max_budget: int, exhausted: dict[str, int]) -> Plan | None:
    if policy not in POLICIES:
        raise ValueError(f"unknown heuristic policy {policy!r}")
    rejected: dict[str, list[str]] = {}
    allowed = []
    for action in actions:
        broken = reject(action, constraints, verified, max_budget, exhausted)
        if broken:
            rejected[action.key] = broken
        else:
            allowed.append(action)
    for goal in goals:
        options = [a for a in allowed if a.task == goal.target]
        if not options:
            continue
        options.sort(key=lambda a: (a.budget_candidates if policy == "cheapest_first" else -a.budget_candidates, a.key))
        chosen = options[0]
        return Plan([chosen], 0.0, {"first_action": chosen.key, "terms": {}, "rejected": rejected, "weights": policy,
                                    "sequence": [chosen.key]})
    return None
