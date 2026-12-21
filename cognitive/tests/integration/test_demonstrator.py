import json

from ace.cli import build_delta
from ace.core.cycle import STEPS, CycleConfig, run_cycle
from ace.memory.ledger import Ledger, apply_delta
from ace.skill_library import SkillRegistry
from ace.world_model import WorldModel


def test_all_six_tasks_are_learned_verified_and_the_composition_reuses_a_skill(config_data):
    config = CycleConfig.from_dict(config_data, 0)
    registry, world = SkillRegistry(), WorldModel()
    report = run_cycle(config, registry, world, config_data)
    assert report.stop_reason == "no_open_goals"
    assert sorted(registry.verified()) == sorted(config_data["tasks"])
    composed = registry.get("sum_top3_unique")
    assert composed.depends_on == ["top3_desc"] and "@top3_desc" in composed.program
    assert all(skill.holdout["accuracy"] == 1.0 and skill.holdout["size"] >= 100 for skill in registry.verified().values())
    assert set(report.steps_seen) == set(STEPS)


def test_failures_teach_the_planner(config_data):
    config = CycleConfig.from_dict(config_data, 0)
    world = WorldModel()
    report = run_cycle(config, SkillRegistry(), world, config_data)
    failed = [a for a in report.actions if not a["success"]]
    assert failed and failed[0]["learn_status"] == "budget"
    assert world.transitions.calibration()["count"] == len(report.actions)
    assert any(key.startswith("exhausted:") for key in world.state.facts)
    # the exhausted budget is not retried: the next attempt on that task uses the larger tier
    retries = [a for a in report.actions if a["task"] == failed[0]["task"]]
    assert [a["tier"] for a in retries] == ["small", "large"]


def test_run_is_deterministic(config_data):
    first = run_cycle(CycleConfig.from_dict(config_data, 0), SkillRegistry(), WorldModel(), config_data)
    second = run_cycle(CycleConfig.from_dict(config_data, 0), SkillRegistry(), WorldModel(), config_data)
    assert first.result_digest() == second.result_digest()
    third = run_cycle(CycleConfig.from_dict(config_data, 1), SkillRegistry(), WorldModel(), config_data)
    assert third.result_digest() != first.result_digest()


def test_limits_stop_a_run_cleanly(config_data):
    data = json.loads(json.dumps(config_data))
    data["limits"]["max_actions"] = 2
    report = run_cycle(CycleConfig.from_dict(data, 0), SkillRegistry(), WorldModel(), data)
    assert report.stop_reason == "action limit" and len(report.actions) == 2


def test_a_second_run_continues_from_the_ledger_and_finds_nothing_to_do(learned, config_data, tmp_path):
    ledger, delta, record = learned
    apply_delta(ledger, delta, "1001")
    assert ledger.verify_chain() == [] and len(ledger.load_registry().verified()) == 6
    second = build_delta(config_data, 0, "1002", Ledger(ledger.root), tmp_path / "d2")
    assert second["skills"] == [] and second["input_head"]["seq"] == 1
    entry = apply_delta(Ledger(ledger.root), tmp_path / "d2", "1002")
    assert entry["seq"] == 2 and Ledger(ledger.root).verify_chain() == []
