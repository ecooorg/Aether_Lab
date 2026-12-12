import json
from pathlib import Path

import pytest

from ace.core.cycle import CycleConfig
from ace.evaluation import PLANNERS, render_planner_markdown, run_planner_comparison, write_planner_report
from ace.memory.serialization import SchemaError, read_json, require_valid

CONFIG = read_json(Path("experiments/configs/demonstrator.json"))
SMALL = {**CONFIG, "tasks": ["sorted_unique", "sum_even"]}


def test_every_planner_is_accepted_by_the_config_schema_and_unknown_ones_are_not():
    for planner in PLANNERS:
        require_valid("experiment_config", {**CONFIG, "planner": planner})
    with pytest.raises(SchemaError):
        require_valid("experiment_config", {**CONFIG, "planner": "magic"})
    assert CycleConfig.from_dict({**CONFIG, "planner": "largest_first"}, 0).planner == "largest_first"
    assert CycleConfig.from_dict(CONFIG, 0).planner == "utility"


def test_the_comparison_is_deterministic_complete_and_writes_both_reports(tmp_path):
    first = run_planner_comparison(SMALL, [0, 1])
    second = run_planner_comparison(SMALL, [0, 1])
    assert first == second
    assert set(first["summary"]) == set(PLANNERS)
    for planner in PLANNERS:
        assert len(first["raw"][planner]) == 2
        assert first["summary"][planner]["all_learned_rate"] == 1.0  # the two easy tasks are learned by every planner
    write_planner_report(first, tmp_path)
    assert json.loads((tmp_path / "planner_comparison.json").read_text())["schema"] == "ace-planner-comparison@1"
    assert "| utility |" in (tmp_path / "planner_comparison.md").read_text()
    assert "largest_first" in render_planner_markdown(first)


def test_an_unknown_planner_stops_the_cycle_instead_of_falling_back():
    from ace.core.cycle import run_cycle
    from ace.skill_library import SkillRegistry
    from ace.world_model import WorldModel

    data = {**SMALL, "planner": "utility"}
    config = CycleConfig.from_dict(data, 0)
    config.planner = "bogus"
    with pytest.raises(ValueError):
        run_cycle(config, SkillRegistry(), WorldModel(), data)
