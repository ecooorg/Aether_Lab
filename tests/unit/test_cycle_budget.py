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
    assert {a["planner"] for a in report.actions} == {"utility"}  # 0.33.7: each action records the planner that chose it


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


def test_the_learner_never_makes_more_oracle_queries_than_the_limit_even_inside_one_iteration():
    from benchmarks.task_families import BY_NAME

    from ace.program_learning.cegis import learn

    free = learn(BY_NAME["sorted_unique"], Budget(Limits()))
    assert free.oracle_queries > 8  # the cap below really cuts a run short
    for cap in (1, 3, 8, free.oracle_queries - 1, free.oracle_queries):
        result = learn(BY_NAME["sorted_unique"], Budget(Limits(max_oracle_queries=cap)))
        assert result.oracle_queries <= cap, cap
    assert learn(BY_NAME["sorted_unique"], Budget(Limits(max_oracle_queries=free.oracle_queries - 1))).status == "budget"


def test_the_fresh_family_is_disjoint_from_the_earlier_families_and_its_references_are_correct():
    from benchmarks.task_families import BY_NAME, FRESH, HELDOUT, TASKS

    names = [t.name for t in FRESH]
    assert len(set(names)) == 6 and not set(names) & {t.name for t in (*TASKS, *HELDOUT)}
    sample = [3, -4, 4, -4, 5, -1, 2, 0]
    expected = {"count_negatives": 3, "sum_positives": 14, "odds_asc": [-1, 3, 5], "count_distinct_evens": 4,
                "sum_distinct_negatives": -5, "span_of_negatives": 3}
    for name, value in expected.items():
        assert BY_NAME[name].check(sample) == value, name
    assert BY_NAME["span_of_negatives"].check([]) == 0
