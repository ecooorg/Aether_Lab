import json
from pathlib import Path

import pytest

from ace.evaluation import render_transfer_markdown, run_transfer, write_transfer_report
from ace.memory.serialization import read_json, require_valid
from benchmarks.datasets import make_splits
from benchmarks.task_families import BY_NAME, HELDOUT, TASKS

EXPERIENCE = read_json(Path("experiments/configs/demonstrator.json"))
HELDOUT_CONFIG = read_json(Path("experiments/configs/heldout_v1.json"))


def test_the_held_out_family_is_disjoint_from_the_demonstrator_and_its_config_is_valid():
    assert not {t.name for t in HELDOUT} & {t.name for t in TASKS}
    assert not set(HELDOUT_CONFIG["tasks"]) & set(EXPERIENCE["tasks"])
    assert HELDOUT_CONFIG["tasks"] == [t.name for t in HELDOUT]
    require_valid("experiment_config", HELDOUT_CONFIG)
    assert all(t.prerequisites == () for t in HELDOUT)  # learnable from scratch, so a fresh start is a fair control


def test_held_out_checkers_do_what_their_descriptions_say():
    cases = {"count_distinct": ([3, 1, 3], 2), "sum_negatives": ([-2, 5, -1], -3), "second_largest_distinct": ([5, 5, 2, 9], 5),
             "sum_top2_unique": ([5, 5, 2, 9], 14), "span_of_evens": ([1, 2, 8, 3], 6), "evens_desc": ([4, 1, 6, 4], [6, 4, 4])}
    for name, (values, expected) in cases.items():
        assert BY_NAME[name].check(values) == expected, name
    assert BY_NAME["second_largest_distinct"].check([7]) == 0 and BY_NAME["span_of_evens"].check([1, 3]) == 0


def test_held_out_splits_are_leak_free_like_the_others():
    for task in HELDOUT:
        splits = make_splits(task.name, 0)
        assert not {tuple(x) for x in splits.train} & {tuple(x) for x in splits.holdout}


def test_the_transfer_run_is_deterministic_and_refuses_overlapping_task_sets(tmp_path):
    small_experience = {**EXPERIENCE, "tasks": ["sorted_unique"]}
    small_heldout = {**HELDOUT_CONFIG, "tasks": ["count_distinct"]}
    first = run_transfer(small_experience, small_heldout, [0])
    assert first == run_transfer(small_experience, small_heldout, [0])
    assert first["summary"]["fresh"]["false_accepted_total"] == 0 and first["summary"]["experienced"]["false_accepted_total"] == 0
    assert first["raw"]["experienced"][0]["carried_in"] >= 1 and first["raw"]["fresh"][0]["carried_in"] == 0
    write_transfer_report(first, tmp_path)
    assert json.loads((tmp_path / "transfer.json").read_text())["schema"] == "ace-transfer@1"
    assert "| experienced |" in render_transfer_markdown(first)
    with pytest.raises(ValueError):
        run_transfer(small_experience, {**small_heldout, "tasks": ["sorted_unique"]}, [0])
