"""The efe planner (expected free energy, idea from the owner's ACAW prototype) runs and records its alternatives."""

import json
from pathlib import Path

from ace.core.cycle import CycleConfig, run_cycle
from ace.planner.utility import negative_free_energy
from ace.skill_library.registry import SkillRegistry
from ace.world_model import WorldModel

ROOT = Path(__file__).resolve().parents[2]


def test_negative_free_energy_is_pragmatic_plus_epistemic() -> None:
    t = {"expected_progress": 0.6, "cost": 0.25, "epistemic_value": 0.3, "information_gain": 9.0, "growth_potential": 9.0}
    assert abs(negative_free_energy(t) - 0.65) < 1e-12


def test_efe_planner_learns_and_records_considered_actions() -> None:
    data = json.loads((ROOT / "experiments/configs/fresh_v4.json").read_text(encoding="utf-8"))
    data["planner"] = "efe"
    report = run_cycle(CycleConfig.from_dict(data, 1), SkillRegistry(), WorldModel(), data)
    assert report.actions
    first = report.actions[0]
    assert first["plan"][0] in first["considered"]
    assert list(first["considered"].values()) == sorted(first["considered"].values(), reverse=True)
