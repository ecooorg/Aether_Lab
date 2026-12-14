"""Regression for ACE Finalize Ledger 49007925522: skill g24_3 calls g24_4 from the same delta and was re-verified first."""

import json
import shutil
from pathlib import Path

import pytest

from ace.cli import main
from ace.memory.ledger import LedgerError, dependency_order


def _skill(directory: Path, skill_id: str, depends_on: list[str]) -> Path:
    path = directory / f"{skill_id}.json"
    path.write_text(json.dumps({"skill_id": skill_id, "depends_on": depends_on, "program": "x", "task_name": skill_id}), encoding="utf-8")
    return path


def test_dependency_order_puts_callees_first_and_refuses_cycles(tmp_path, monkeypatch):
    import ace.memory.ledger as ledger_module

    class Stub:
        def __init__(self, data):
            self.depends_on = data["depends_on"]

    monkeypatch.setattr(ledger_module.Skill, "from_dict", staticmethod(lambda data: Stub(data)))
    files = [_skill(tmp_path, "g24_3", ["g24_4"]), _skill(tmp_path, "g24_4", ["g22_5"]), _skill(tmp_path, "g24_0", [])]
    assert [p.stem for p in dependency_order(files)] == ["g24_0", "g24_4", "g24_3"]
    cycle = [_skill(tmp_path, "a", ["b"]), _skill(tmp_path, "b", ["a"])]
    with pytest.raises(LedgerError):
        dependency_order(cycle)


def test_a_curriculum_delta_whose_skill_calls_a_later_skill_is_finalized(tmp_path):
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    for seed in range(1, 4):  # three runs: later families may call skills learned earlier in the same run
        out = tmp_path / f"d{seed}"
        assert main(["run-experiment", "--config", "experiments/configs/curriculum_v1.json", "--ledger-dir", str(ledger),
                     "--out-dir", str(out), "--seed", str(seed), "--run-id", str(100 + seed)]) == 0
        assert main(["finalize", "--delta", str(out), "--ledger-dir", str(ledger), "--run-id", str(100 + seed)]) == 0
        shutil.rmtree(out)
