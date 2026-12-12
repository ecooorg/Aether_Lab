import json
from pathlib import Path

from ace.core.cycle import CycleConfig, run_cycle
from ace.core.limits import Budget, LimitReached, Limits
from ace.skill_library import SkillRegistry
from ace.world_model import WorldModel

DEMO = json.loads(Path("experiments/configs/demonstrator.json").read_text())


def run(**limits):
    data = json.loads(json.dumps(DEMO))
    data["limits"].update(limits)
    config = CycleConfig.from_dict(data, 0)
    return run_cycle(config, SkillRegistry(), WorldModel(), data)


def test_the_cycle_wide_candidate_budget_bounds_the_sum_over_all_actions():
    report = run(max_candidates=30_000)
    assert report.stop_reason == "candidate limit"
    assert report.totals["candidates"] <= 30_000  # the per-action budgets can no longer add up past the cycle limit
    assert len(report.actions) >= 1


def test_the_oracle_query_budget_is_enforced():
    report = run(max_oracle_queries=100)
    assert report.stop_reason == "oracle query limit"
    assert len(report.actions) >= 1


def test_a_generous_budget_changes_nothing():
    report = run()
    assert report.stop_reason in {"completed", "no_open_goals"}
    assert len(report.new_skills) == 6


def test_budget_helpers():
    budget = Budget(Limits(max_candidates=10, max_oracle_queries=5))
    assert (budget.remaining_candidates(), budget.remaining_queries()) == (10, 5)
    budget.charge(4, 2)
    assert (budget.remaining_candidates(), budget.remaining_queries()) == (6, 3)
    budget.check_totals()
    budget.charge(6, 0)
    try:
        budget.check_totals()
    except LimitReached as stop:
        assert "candidate" in str(stop)
    else:
        raise AssertionError("an exhausted candidate budget must stop the cycle")
