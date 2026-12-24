"""0.7.0: structural novelty, parent-side timing, cost and self-model forecasts, probes, task ladder, niches, ACE."""

import json

import pytest

from polygon import (
    ace_bridge,
    benchmark,
    compare,
    curriculum,
    evaluate,
    evidence,
    export,
    external_timing,
    generated,
    niches,
    normalize,
    propose,
    submission,
    tasks,
    varied,
)

FAST = "def unique_sorted(values):\n    return sorted(set(values))\n"
LOOP = (
    "def unique_sorted(values):\n    result = []\n    for value in set(values):\n        result.append(value)\n"
    "    result.sort()\n    return result\n"
)
LOOP_RENAMED = LOOP.replace("value", "x").replace("result", "out")
LOOP_REFORMATTED = '"""Same program, other layout."""\n' + LOOP.replace("    ", "  ").replace("\n", "\n\n")


def doc(source, project="aether_reverse", kind="model", task="unique_sorted", **extra):
    return {
        "schema": submission.SCHEMA,
        "project": project,
        "project_sha": "a" * 40,
        "task": task,
        "source": source,
        "generator": {"kind": kind, **extra.pop("generator", {})},
        **extra,
    }


def test_renamed_or_reformatted_candidates_share_one_structure():
    assert normalize.structure_digest(LOOP) == normalize.structure_digest(LOOP_RENAMED.replace("    ", "  "))
    assert normalize.structure_digest(LOOP) != normalize.structure_digest(FAST)


def test_a_renamed_accepted_candidate_is_not_novel(tmp_path):
    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    first = evaluate.evaluate(submission.parse(doc(LOOP)), ledger)
    again = evaluate.evaluate(submission.parse(doc(LOOP_REFORMATTED, project="aether_genesis", kind="search")), ledger)
    assert first["verdict"] == again["verdict"] == "accepted"
    assert (first["novel"], again["novel"]) == (True, False)
    assert first["candidate"]["structure_sha256"] == again["candidate"]["structure_sha256"]


def test_parent_side_timing_sees_no_speedup_in_the_baseline_itself():
    measurement = external_timing.measure("unique_sorted", tasks.get("unique_sorted").baseline_source(), rounds=5)
    assert measurement["method"] == "external_paired@1"
    assert all(0.7 < s["median_ratio"] < 1.4 for s in measurement["sets"].values())
    assert benchmark.evaluate(measurement)["verdict"] == "rejected"


def test_a_broken_candidate_fails_timing_instead_of_lying():
    with pytest.raises(external_timing.TimingError):
        external_timing.measure("unique_sorted", "import os\n", rounds=1, warmup=0)


def test_cost_and_prediction_are_validated_and_recorded(tmp_path):
    for bad in (
        {"prediction": {"p_accept": 1.5}},
        {"prediction": 0.3},
        {"generator": {"cost": {"tokens": -1}}},
        {"generator": {"cost": {"dollars": 1}}},
    ):
        with pytest.raises(submission.SubmissionError):
            submission.parse(doc(FAST, **bad))
    sub = submission.parse(doc(FAST, prediction={"p_accept": 0.8}, generator={"cost": {"tokens": 500, "requests": 1}}))
    record = evaluate.evaluate(sub, evidence.Ledger(tmp_path / "l.jsonl"), measure=False)
    assert record["prediction"] == {"p_accept": 0.8} and record["generator"]["cost"]["tokens"] == 500


def test_comparison_reports_cost_intervals_self_model_and_initiative(tmp_path):
    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    evaluate.evaluate(
        submission.parse(doc(FAST, prediction={"p_accept": 0.9}, generator={"cost": {"tokens": 1000}})), ledger
    )
    wrong = "def unique_sorted(values):\n    return list(values)\n"
    evaluate.evaluate(
        submission.parse(doc(wrong, prediction={"p_accept": 0.2}, generator={"cost": {"tokens": 1000}})), ledger
    )
    total = compare.build(ledger)["projects"]["aether_reverse"]["total"]
    assert total["novel_per_1k_tokens"] == 0.5 and total["novel_rate_ci95"][0] < 0.5 < total["novel_rate_ci95"][1]
    assert total["self_model"]["forecasts"] == 2 and total["self_model"]["skill"] > 0  # 0.9 / 0.2 beat a flat 0.5
    assert compare.build(ledger)["projects"]["aether_reverse"]["initiative"]["tasks_touched"] == 1
    assert compare.wilson(0, 0) is None


def test_the_ladder_opens_the_next_level_after_an_acceptance():
    assert {"kth_distinct_l0", "window_max_sum_l0"} <= curriculum.unlocked([])
    assert "kth_distinct_l1" not in curriculum.unlocked([])
    opened = curriculum.unlocked([{"task": {"id": "kth_distinct_l0"}, "verdict": "accepted"}])
    assert "kth_distinct_l1" in opened and "kth_distinct_l2" not in opened
    assert len(curriculum.levels()) == 4 * (14 + len(varied.FAMILIES) + generated.active_count()) and all(
        tasks.get(lv.task_id).kind == "solve" for lv in curriculum.levels()
    )
    assert set(export.build()["tasks"]) == tasks.open_ids([])
    assert set(propose.task_table([], 4)) == tasks.open_ids([])


def test_niches_keep_one_elite_per_shape():
    archive = niches.elites([(2.0, FAST), (1.0, LOOP), (3.0, LOOP_RENAMED)])
    assert len(archive) == 2 and max(archive.values())[1] == LOOP_RENAMED
    prompt = propose.build_prompt(
        tasks.get("unique_sorted"),
        {"style": "rethink", "parent": "none", "inspirations": 2},
        [(2.0, FAST), (1.0, LOOP)],
        __import__("random").Random(1),
    )
    assert "Occupied niches" in prompt and "another structural niche" in prompt


def test_ace_translates_programs_into_solve_policy_python():
    _, _, Call, Var, _ = ace_bridge._ace()
    task = tasks.get("kth_distinct_l1")
    program = Call("head", None, (Call("drop", 1, (Call("sort", None, (Call("unique", None, (Var("x"),)),)),)),))
    source = ace_bridge.to_python(program, task)
    assert source is not None
    function = tasks.load(source, task)
    for values in ([], [5], [3, 1, 3, 2], [7, 7, 7, 1]):
        assert function(values) == task.reference(values)


def test_proposer_forecast_is_a_laplace_rate():
    records = [
        {"task": {"id": "t"}, "verdict": v, "generator": {"name": "lab-proposer", "strategy": {"id": "s"}}}
        for v in ("accepted", "rejected", "rejected")
    ]
    assert propose.forecast(records, "t", "s") == 0.4 and propose.forecast([], "t", "s") == 0.5
    assert json.dumps(propose.forecast(records, "t", "other"))


def test_report_renders_every_project_and_generator(tmp_path):
    from polygon import report, status

    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    evaluate.evaluate(
        submission.parse(doc(FAST, prediction={"p_accept": 0.7}, generator={"name": "g1", "cost": {"tokens": 10}})),
        ledger,
        measure=False,
    )
    text = report.render(status.build(ledger), compare.build(ledger), export.build())
    assert "| aether_reverse |" in text and "| g1 |" in text and "ladder levels locked" in text
