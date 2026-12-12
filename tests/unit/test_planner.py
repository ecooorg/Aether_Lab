from ace.core.goals import generate_goals
from ace.planner.bounded_search import plan
from ace.planner.candidates import Action, generate
from ace.planner.utility import UtilityWeights, reject, terms, utility
from ace.skill_library import SkillRegistry
from ace.world_model import Fact, WorldModel, default_constraints
from benchmarks.task_families import BY_NAME, TASKS

NAMES = [t.name for t in TASKS]
BUDGETS = {"small": 20_000, "large": 60_000}


def setup():
    goals = generate_goals(SkillRegistry(), NAMES)
    return goals, generate(goals, BUDGETS), default_constraints(60_000)


def test_hard_constraints_are_enforced_before_ranking():
    goals, actions, constraints = setup()
    chosen = plan(actions, goals, WorldModel(), set(), constraints, depth=3, width=4, max_budget=60_000)
    assert chosen is not None
    assert "learn:sum_top3_unique:large" in chosen.explanation["rejected"]  # prerequisite skill missing
    assert all(a.task != "sum_top3_unique" for a in chosen.actions)


def test_composition_becomes_available_once_its_prerequisite_is_verified():
    goals, actions, constraints = setup()
    open_goals = [g for g in goals if g.target == "sum_top3_unique"]
    chosen = plan(generate(open_goals, BUDGETS), open_goals, WorldModel(), {"top3_desc"}, constraints, depth=1, width=2, max_budget=60_000)
    assert chosen is not None and chosen.actions[0].task == "sum_top3_unique"


def test_an_exhausted_budget_is_never_repeated():
    goals, actions, constraints = setup()
    world = WorldModel()
    world.state.put(Fact("exhausted:value_span", "observed", 20_000, 1.0, ["cegis"]))
    only = [g for g in goals if g.target == "value_span"]
    chosen = plan(generate(only, BUDGETS), only, world, set(), constraints, depth=1, width=2, max_budget=60_000)
    assert chosen is not None and chosen.actions[0].tier == "large"
    assert "learn:value_span:small" in chosen.explanation["rejected"]


def test_unknown_task_and_oversized_budget_are_rejected():
    constraints = default_constraints(60_000)
    assert "known_task" in reject(Action("learn", "nope", "small", 100), constraints, set(), 60_000)
    assert "budget_within_limit" in reject(Action("learn", "sum_even", "huge", 10**9), constraints, set(), 60_000)


def test_no_permitted_action_returns_none():
    goals = generate_goals(SkillRegistry(), ["sum_top3_unique"])
    assert plan(generate(goals, BUDGETS), goals, WorldModel(), set(), default_constraints(60_000), depth=2, width=2, max_budget=60_000) is None


def test_utility_terms_are_explainable_and_planning_is_deterministic():
    goals, actions, constraints = setup()
    a = plan(actions, goals, WorldModel(), set(), constraints, depth=3, width=4, max_budget=60_000)
    b = plan(actions, goals, WorldModel(), set(), constraints, depth=3, width=4, max_budget=60_000)
    assert [x.key for x in a.actions] == [x.key for x in b.actions]
    t = terms(a.actions[0], next(g for g in goals if g.target == a.actions[0].task), WorldModel(), set(), 60_000)
    assert set(t) == {"expected_progress", "information_gain", "growth_potential", "cost", "risk", "p_success", "epistemic_value"}
    assert utility(t) == utility(t, UtilityWeights())
    assert utility(t, UtilityWeights(cost=0.0, risk=0.0)) > utility(t)


def test_goals_come_from_measurable_gaps():
    assert len(generate_goals(SkillRegistry(), NAMES)) == len(NAMES)
    assert generate_goals(SkillRegistry(), ["not_a_task"]) == []
    assert BY_NAME["sum_even"].family == "aggregate"


def test_heuristic_planners_obey_the_same_hard_constraints_and_their_fixed_rules():
    from ace.planner.heuristic import POLICIES, heuristic_plan

    goals, actions, constraints = setup()
    cheap = heuristic_plan("cheapest_first", actions, goals, set(), constraints, max_budget=60_000, exhausted={})
    large = heuristic_plan("largest_first", actions, goals, set(), constraints, max_budget=60_000, exhausted={})
    assert cheap is not None and large is not None
    assert cheap.actions[0].tier == "small" and large.actions[0].tier == "large"
    assert cheap.actions[0].task == goals[0].target  # configured order
    assert "learn:sum_top3_unique:large" in cheap.explanation["rejected"]  # prerequisite missing, as for the utility planner
    exhausted = heuristic_plan("cheapest_first", [a for a in actions if a.task == "value_span"], [g for g in goals if g.target == "value_span"],
                               set(), constraints, max_budget=60_000, exhausted={"value_span": 20_000})
    assert exhausted is not None and exhausted.actions[0].tier == "large"
    assert heuristic_plan("cheapest_first", [], goals, set(), constraints, max_budget=60_000, exhausted={}) is None
    assert set(POLICIES) == {"cheapest_first", "largest_first"}
    try:
        heuristic_plan("bogus", actions, goals, set(), constraints, max_budget=60_000, exhausted={})
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown policy must be refused")
