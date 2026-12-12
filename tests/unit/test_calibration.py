import json
from pathlib import Path

import pytest
from benchmarks.task_families import BY_NAME, FRESH, FRESH2, HELDOUT, TASKS

from ace.core.cycle import CycleConfig
from ace.evaluation import run_calibration

DEMO = json.loads(Path("experiments/configs/demonstrator.json").read_text())


def test_weights_are_read_from_the_configuration_and_default_to_empty():
    assert CycleConfig.from_dict(DEMO, 0).weights == {}
    data = {**DEMO, "weights": {"cost": 2, "risk": 3}}
    assert CycleConfig.from_dict(data, 0).weights == {"cost": 2.0, "risk": 3.0}


def test_calibration_refuses_overlapping_train_and_evaluation_seeds():
    with pytest.raises(ValueError, match="overlap"):
        run_calibration(DEMO, [1, 2], [2, 3])


def test_fresh2_is_disjoint_and_its_composition_tasks_name_real_prerequisites():
    earlier = {t.name for t in (*TASKS, *HELDOUT, *FRESH)}
    names = [t.name for t in FRESH2]
    assert len(set(names)) == 6 and not set(names) & earlier
    with_prerequisites = {t.name: t.prerequisites for t in FRESH2 if t.prerequisites}
    assert with_prerequisites == {"sum_distinct_positives": ("sum_positives",), "span_of_positives": ("value_span",)}
    sample = [3, -4, 4, -4, 5, -1, 2, 0, 3]
    expected = {"count_odd": 4, "count_distinct_negatives": 2, "evens_asc": [-4, -4, 0, 2, 4], "sum_distinct_positives": 14,
                "span_of_positives": 3, "sum_of_odds": 10}
    for name, value in expected.items():
        assert BY_NAME[name].check(sample) == value, name


def test_fresh3_is_disjoint_has_real_prerequisites_and_correct_references():
    from benchmarks.task_families import FRESH3

    earlier = {t.name for t in (*TASKS, *HELDOUT, *FRESH, *FRESH2)}
    names = [t.name for t in FRESH3]
    assert len(set(names)) == 6 and not set(names) & earlier
    prerequisites = {t.name: t.prerequisites for t in FRESH3 if t.prerequisites}
    assert prerequisites == {"sum_distinct_odds": ("sum_of_odds",), "count_distinct_odds": ("count_distinct",), "span_of_odds": ("value_span",)}
    sample = [3, -4, 4, -4, 5, -1, 2, 0, 3]
    expected = {"count_even": 5, "odds_desc": [5, 3, 3, -1], "sum_distinct_odds": 7, "count_distinct_odds": 3, "span_of_odds": 6,
                "second_smallest_distinct": -1}
    for name, value in expected.items():
        assert BY_NAME[name].check(sample) == value, name
    assert BY_NAME["second_smallest_distinct"].check([5]) == 0


def test_fresh4_is_a_disjoint_ladder_with_correct_references():
    from benchmarks.task_families import FRESH3, FRESH4

    earlier = {t.name for t in (*TASKS, *HELDOUT, *FRESH, *FRESH2, *FRESH3)}
    names = [t.name for t in FRESH4]
    assert len(set(names)) == 6 and not set(names) & earlier
    assert {t.name for t in FRESH4 if t.prerequisites} == set(names) - {"abs_sorted"}
    sample = [3, -4, 4, -4, 5, -1, 2, 0, 3]
    expected = {"abs_sorted": [0, 1, 2, 3, 3, 4, 4, 4, 5], "abs_top3": [5, 4, 4], "abs_span": 5, "sum_abs_top3": 13,
                "sum_abs_top3_distinct": 12, "abs_top3_span": 1}
    for name, value in expected.items():
        assert BY_NAME[name].check(sample) == value, name
    config = json.loads(Path("experiments/configs/fresh_v4.json").read_text(encoding="utf-8"))
    assert config["tasks"] == names and config["limits"]["max_actions"] == 2


def test_fresh5_is_a_disjoint_ladder_with_correct_references():
    from benchmarks.task_families import FRESH3, FRESH4, FRESH5

    earlier = {t.name for t in (*TASKS, *HELDOUT, *FRESH, *FRESH2, *FRESH3, *FRESH4)}
    names = [t.name for t in FRESH5]
    assert len(set(names)) == 6 and not set(names) & earlier
    assert {t.name for t in FRESH5 if t.prerequisites} == {"sum_mod3", "count_distinct_mod3", "top3_mod3_desc", "sum_top3_mod3"}
    sample = [3, -4, 4, -4, 5, -1, 2, 0, 3]
    expected = {"mod3_values": [0, 2, 1, 2, 2, 2, 2, 0, 0], "count_mod3_zero": 3, "sum_mod3": 11, "count_distinct_mod3": 3,
                "top3_mod3_desc": [2, 2, 2], "sum_top3_mod3": 6}
    for name, value in expected.items():
        assert BY_NAME[name].check(sample) == value, name
    config = json.loads(Path("experiments/configs/fresh_v5.json").read_text(encoding="utf-8"))
    assert config["tasks"] == names and config["limits"]["max_actions"] == 2
