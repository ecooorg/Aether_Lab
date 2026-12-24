"""L5: solve tasks (correctness only), per-run hidden inputs and per-project novelty."""

import json

import pytest

from polygon import evaluate, evidence, generated, publish, solve_tasks, submission, tasks, varied

SOLVE = sorted(t.id for t in tasks.REGISTRY.values() if t.kind == "solve")
KADANE = (
    "def max_subarray_sum(values):\n    if not values:\n        return 0\n    best = values[0]\n"
    "    current = values[0]\n    for value in values[1:]:\n        current = max(value, current + value)\n"
    "        best = max(best, current)\n    return best\n"
)
KADANE_RENAMED = KADANE.replace("current", "running")
WRONG = "def max_subarray_sum(values):\n    return sum(values)\n"


def sub(source, project="aether_reverse", kind="model"):
    return submission.parse(
        {
            "schema": submission.SCHEMA,
            "project": project,
            "project_sha": "a" * 40,
            "task": "max_subarray_sum",
            "source": source,
            "generator": {"kind": kind},
        }
    )


@pytest.mark.parametrize("task_id", SOLVE)
def test_stub_passes_the_policy_and_examples_match_the_reference(task_id):
    task = tasks.get(task_id)
    tasks.check_source(task.baseline_source(), task)
    for example in task.examples():
        assert task.reference(list(example["input"])) == example["output"]
    inputs = solve_tasks.hidden_inputs(task.inputs, 1)
    assert inputs != solve_tasks.hidden_inputs(task.inputs, 2)  # a new seed draws new hidden inputs


def test_references_on_known_cases():
    assert solve_tasks.max_subarray_sum([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
    assert solve_tasks.max_subarray_sum([-3, -1]) == -1
    assert solve_tasks.longest_increasing_run([1, 2, 2, 3, 4, 1]) == 3
    assert solve_tasks.lis_length([10, 9, 2, 5, 3, 7, 101, 18]) == 4
    assert solve_tasks.balanced_brackets([1, 3, 4, 2]) == 1 and solve_tasks.balanced_brackets([1, 3, 2, 4]) == 0
    assert solve_tasks.run_length_encode([2, 2, 0, 2]) == [2, 2, 0, 1, 2, 1]
    assert solve_tasks.min_coins([11, 1, 2, 5]) == 3 and solve_tasks.min_coins([3, 2]) == -1
    assert solve_tasks.min_coins([0, 7]) == 0 and solve_tasks.min_coins([]) == -1


def test_solve_policy_refuses_escapes_without_running_them():
    task = tasks.get("max_subarray_sum")
    for bad in (
        "import os\ndef max_subarray_sum(values):\n    return 0\n",
        "def max_subarray_sum(values):\n    return values.__class__\n",
        "def max_subarray_sum(values):\n    return open('x')\n",
        "def max_subarray_sum(values):\n    return eval('1')\n",
        "def max_subarray_sum(values):\n    f = lambda v: v\n    return 0\n",
        "def max_subarray_sum(values):\n    return 2 ** 10\n",
        "def max_subarray_sum(values):\n    return _x\n",
    ):
        with pytest.raises(tasks.PolicyError):
            tasks.check_source(bad, task)
    tasks.check_source(KADANE, task)


def test_solve_acceptance_is_correctness_and_novelty_is_per_project(tmp_path, monkeypatch):
    monkeypatch.setenv("LAB_FIXTURE_SEED", "4242")
    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    assert evaluate.evaluate(sub(WRONG), ledger)["verdict"] == "rejected"
    first = evaluate.evaluate(sub(KADANE), ledger)
    renamed = evaluate.evaluate(sub(KADANE_RENAMED), ledger)
    other = evaluate.evaluate(sub(KADANE_RENAMED, project="aether_genesis", kind="search"), ledger)
    assert [r["verdict"] for r in (first, renamed, other)] == ["accepted"] * 3
    assert [r["novel"] for r in (first, renamed, other)] == [True, False, True]
    assert first["fixtures"]["seed"] == 4242 and first["task"]["kind"] == "solve" and "benchmark" not in first
    out = tmp_path / "out.jsonl"
    publish.merge(tmp_path / "none.jsonl", ledger.path, out)
    assert [r["novel"] for r in evidence.Ledger(out).records()] == [False, True, False, True]


def test_speed_task_digests_did_not_change():
    assert tasks.get("unique_sorted").digest().startswith("a5fd62aa4b43")
    assert json.dumps(tasks.get("count_distinct").examples()) == "[]"


def test_comparison_counts_per_project_generator_and_family(tmp_path):
    from polygon import compare

    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    evaluate.evaluate(sub(KADANE), ledger)
    evaluate.evaluate(sub(WRONG, project="aether_genesis", kind="search"), ledger)
    evaluate.evaluate(sub(KADANE, project="aether_genesis", kind="model"), ledger)  # refused for Genesis
    result = compare.build(ledger)
    reverse, genesis = result["projects"]["aether_reverse"], result["projects"]["aether_genesis"]
    assert reverse["solved"] == ["max_subarray_sum"] and reverse["total"]["novel_per_attempt"] == 1.0
    assert genesis["total"]["refused"] == 1 and genesis["by_family"]["solve"]["attempts"] == 2
    assert genesis["total"]["novel_per_attempt"] == 0.0
    assert (
        result["solve_tasks"] == 6 + 4 * (14 + len(varied.FAMILIES) + generated.active_count())
    )  # six fixed, all others are families x four levels
