import json
from pathlib import Path

from benchmarks.datasets import make_splits
from benchmarks.task_families import TASKS

from ace.program_learning.dsl import Program, run
from ace.skill_library import SkillRegistry
from ace.world_model import WorldModel
from ace.core.cycle import CycleConfig, run_cycle

HERE = Path(__file__).parent
GOLDEN = json.loads((HERE / "golden_programs.json").read_text())


def test_learned_programs_are_stable(config_data):
    registry = SkillRegistry()
    run_cycle(CycleConfig.from_dict(config_data, 0), registry, WorldModel(), config_data)
    assert {k: v.program for k, v in registry.verified().items()} == GOLDEN


def test_golden_programs_stay_correct_on_fresh_data():
    from ace.skill_library.registry import LoadedSkill

    skills = {"top3_desc": LoadedSkill(Program.parse(GOLDEN["top3_desc"]))}
    for task in TASKS:
        program = Program.parse(GOLDEN[task.name])
        for seed in (11, 12):
            for x in make_splits(task.name, seed).holdout:
                assert run(program, {"x": list(x)}, skills=skills) == task.check(list(x)), (task.name, x)


def test_skill_signatures_do_not_depend_on_alphabetical_order():
    """A skill may depend on one whose id sorts later (found by the benchmark: score 0.0)."""
    from ace.program_learning.dsl import signatures

    from ace.skill_library.registry import LoadedSkill

    skills = {"aaa": LoadedSkill(Program.parse("(sum (@zzz x))")), "zzz": LoadedSkill(Program.parse("(take:2 (sort x))"))}
    sigs = signatures(skills)
    assert sigs["aaa"][1] == "int" and sigs["zzz"][1] == "list"


def test_dependency_cycles_are_rejected():
    import pytest

    from ace.program_learning.dsl import DslError, signatures
    from ace.skill_library.registry import LoadedSkill

    with pytest.raises(DslError):
        signatures({"a": LoadedSkill(Program.parse("(@b x)")), "b": LoadedSkill(Program.parse("(@a x)"))})


def test_no_train_holdout_leakage_for_any_seed():
    for task in TASKS:
        for seed in range(6):
            s = make_splits(task.name, seed)
            assert not (s.digests("train") & s.digests("holdout"))
