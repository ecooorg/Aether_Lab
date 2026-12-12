import pytest

from ace.world_model import Fact, State, Transitions, WorldModel, WorldModelError, brier, calibration_table, check_all, default_constraints
from ace.world_model.uncertainty import Beta, information_gain_proxy


def test_fact_kinds_need_evidence_where_trust_is_claimed():
    with pytest.raises(WorldModelError):
        Fact("a", "observed", 1, 1.0)
    with pytest.raises(WorldModelError):
        Fact("a", "inferred", 1, 0.9)
    with pytest.raises(WorldModelError):
        Fact("a", "magic", 1, 0.9, ["e"])
    with pytest.raises(WorldModelError):
        Fact("a", "hypothesis", 1, 1.5)
    assert Fact("a", "hypothesis", 1, 0.2).evidence == []


def test_a_hypothesis_cannot_silently_become_an_observation():
    state = State()
    state.put(Fact("rule", "hypothesis", "x", 0.3))
    with pytest.raises(WorldModelError):
        state.put(Fact("rule", "observed", "x", 1.0, ["e"]))
    state.put(Fact("rule", "inferred", "x", 0.8, ["held-out test"]))
    state.put(Fact("rule", "counterexample", "x", 1.0, ["input [1]"]))
    assert [f.key for f in state.of_kind("counterexample")] == ["rule"]


def test_state_round_trip():
    world = WorldModel()
    world.state.put(Fact("k", "observed", {"a": 1}, 1.0, ["registry"]))
    world.transitions.observe("t", "f", "learn", True, 0.5)
    again = WorldModel.from_dict(world.to_dict())
    assert again.to_dict() == world.to_dict()


def test_transition_statistics_and_hierarchical_prior():
    t = Transitions()
    assert t.predict("a", "fam", "learn").p_success == 0.5
    for _ in range(4):
        t.observe("a", "fam", "learn", True)
    assert t.predict("a", "fam", "learn").p_success > 0.7
    sibling = t.predict("other", "fam", "learn").p_success
    stranger = t.predict("other", "different", "learn").p_success
    assert sibling > stranger > 0.5  # a sibling task borrows its family's record, another family the pooled record (0.22.0)


def test_new_tasks_borrow_outcomes_of_the_same_kind_and_tier():
    t = Transitions()
    for name in ("a", "b", "c"):
        t.observe(name, "gen_d2", f"learn:{name}:small", True)
        t.observe(name, "gen_d2", f"learn:{name}:large", False)
    small, large = t.predict("new", "gen_d2", "learn:new:small").p_success, t.predict("new", "gen_d2", "learn:new:large").p_success
    assert small > 0.7 and large < 0.3  # before 0.22.0 every new task got 0.5
    t.observe("a", "gen_d2", "learn:a:small", False)
    t.observe("a", "gen_d2", "learn:a:small", False)
    assert t.predict("a", "gen_d2", "learn:a:small").p_success < small  # the task's own record still counts


def test_prediction_errors_are_recorded_and_calibration_is_measurable():
    t = Transitions()
    t.observe("a", "f", "learn", True, 0.9)
    t.observe("a", "f", "learn", False, 0.9)
    cal = t.calibration()
    assert cal["count"] == 2 and cal["brier"] == pytest.approx(((0.1) ** 2 + (0.9) ** 2) / 2)
    assert t.records[1]["error"] == pytest.approx(0.9)


def test_uncertainty_helpers():
    assert Beta(0, 0).mean == 0.5
    assert information_gain_proxy(Beta(0, 0)) == pytest.approx(1.0)
    assert information_gain_proxy(Beta(50, 50)) < 0.05
    assert brier([]) == 0.0
    assert calibration_table([(0.9, True), (0.95, True), (0.1, False)])[0]["observed_rate"] == 0.0


def test_constraints_fail_closed():
    constraints = default_constraints(100)
    ok = {"budget_candidates": 50, "task_known": True, "prerequisites_met": True, "exhausted_budget": 0}
    assert check_all(constraints, ok) == []
    assert "budget_within_limit" in check_all(constraints, {**ok, "budget_candidates": 500})
    assert "no_repeat_of_exhausted_budget" in check_all(constraints, {**ok, "exhausted_budget": 50})
    assert check_all(constraints, {}) != []  # a missing key makes the predicate raise: violated


def test_expected_information_gain_is_exact_and_falls_with_evidence() -> None:
    from ace.world_model import Beta, expected_information_gain

    assert abs(expected_information_gain(Beta(0, 0)) - 1.0) < 1e-9  # the uniform prior is the scale
    gains = [expected_information_gain(Beta(n, n)) for n in (0, 2, 10, 100)]
    assert gains == sorted(gains, reverse=True) and gains[-1] < 0.02
    assert expected_information_gain(Beta(20, 0)) < expected_information_gain(Beta(10, 10))
