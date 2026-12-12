from benchmarks.datasets import EDGE_CASES, make_splits
from benchmarks.task_families import TASKS
from benchmarks.scoring import accuracy, summarize
from benchmarks.baselines import handwritten, memorizer


def test_splits_are_deterministic_and_disjoint():
    for task in TASKS:
        a, b = make_splits(task.name, 3), make_splits(task.name, 3)
        assert a == b
        assert not (a.digests("train") & a.digests("holdout"))
        assert not (a.digests("validation") & a.digests("holdout"))
        assert not (a.digests("train") & a.digests("validation"))
        assert len(a.holdout) == 100


def test_different_seeds_give_different_splits():
    assert make_splits("sum_even", 1).holdout != make_splits("sum_even", 2).holdout


def test_edge_cases_include_the_empty_list_and_duplicates():
    assert () in EDGE_CASES and (2, 2, 2) in EDGE_CASES


def test_scoring_and_baselines_do_not_leak():
    task = next(t for t in TASKS if t.name == "sum_even")
    assert accuracy(task, task.check, 0) == 1.0
    assert accuracy(task, None, 0) == 0.0
    assert accuracy(task, handwritten(task), 0) < 1.0
    assert accuracy(task, memorizer(task, 0), 0) < 0.5  # unseen evaluation inputs
    summary = summarize([{"accuracy": {"a": 1.0, "b": 0.5}, "accepted": 2, "false_accepted": 1, "learned": 2, "oracle_queries": 10,
                          "reused": 1, "counterexamples": 3, "brier": 0.2, "candidates": 100}])
    assert summary["task_success_rate"] == 0.5 and summary["false_acceptance_rate"] == 0.5 and summary["examples_per_skill"] == 5
