"""0.10.0 (plan X1): metamorphic checks, self-model calibration per task class, external checkpoints."""

import json
import random

import pytest

from polygon import checkpoint, compare, evaluate, evidence, metamorphic, report, submission, tasks


def doc(source, task, kind="model", **extra):
    return {
        "schema": submission.SCHEMA,
        "project": "aether_reverse",
        "project_sha": "a" * 40,
        "task": task,
        "source": source,
        "generator": {"kind": kind},
        **extra,
    }


def test_every_declared_property_holds_for_the_reference():
    rng = random.Random(5)
    for task_id, props in metamorphic.PROPERTIES.items():
        task = tasks.get(task_id)  # every declared task exists
        assert props and set(props) <= set(metamorphic.TRANSFORMS)
        draw = task.inputs or (lambda r: [r.randint(-6, 6) for _ in range(r.randint(0, 30))])
        for trial in range(300):
            values = draw(rng)
            for prop in props:
                changed = metamorphic.TRANSFORMS[prop](list(values), random.Random(trial))
                assert task.reference(list(changed)) == task.reference(list(values)), (task_id, prop, values)


def test_properties_do_not_change_task_digests():
    digest = tasks.get("unique_sorted").digest()
    assert "metamorphic" not in json.dumps(tasks.get("unique_sorted").__dict__, default=str)
    assert digest == tasks.get("unique_sorted").digest()


def test_variants_are_deterministic_and_skip_trivial_inputs():
    inputs = {"h0": [], "h1": [5], "h2": [3, 1, 2], "h3": [4, 4, 1]}
    first = metamorphic.variants("count_distinct", inputs, 11)
    assert first == metamorphic.variants("count_distinct", inputs, 11)
    assert {original for _, original, _ in first.values()} == {"h2", "h3"}
    assert {prop for prop, _, _ in first.values()} == {"permutation", "duplication"}
    assert metamorphic.variants("lis_length", inputs, 11) == {}


def test_violations_count_per_property():
    variant_map = {"m_permutation_h2": ("permutation", "h2", [2, 1, 3]), "m_duplication_h2": ("duplication", "h2", [])}
    assert metamorphic.violations(variant_map, {"h2": 3, "m_permutation_h2": 3, "m_duplication_h2": 4}) == {
        "duplication": 1
    }


def test_a_correct_candidate_passes_and_records_its_properties(tmp_path):
    source = "def count_distinct(values):\n    return len(set(values))\n"
    record = evaluate.evaluate(
        submission.parse(doc(source, "count_distinct")), evidence.Ledger(tmp_path / "e.jsonl"), measure=False
    )
    assert record["reasons"] == ["correct, benchmark not run"]
    assert record["fixtures"]["metamorphic"] == ["permutation", "duplication"]


def test_a_candidate_that_breaks_a_property_is_rejected_with_its_name(tmp_path, monkeypatch):
    # stands in for a candidate that is right on every hidden input but answers a reversed copy differently
    real = metamorphic.violations
    monkeypatch.setattr(metamorphic, "violations", lambda v, o: {**real(v, o), "reversal": 2})
    source = "def max_subarray_sum(values):\n    best = 0\n    return best\n"
    sub = submission.parse(doc(source, "max_subarray_sum"))
    record = evaluate.evaluate(sub, evidence.Ledger(tmp_path / "e.jsonl"))
    assert record["verdict"] == "rejected" and record["reasons"][0].startswith("correctness")
    good = (
        "def max_subarray_sum(values):\n    if not values:\n        return 0\n    best = values[0]\n"
        "    current = values[0]\n    for value in values[1:]:\n        current = max(value, current + value)\n"
        "        best = max(best, current)\n    return best\n"
    )
    record = evaluate.evaluate(submission.parse(doc(good, "max_subarray_sum")), evidence.Ledger(tmp_path / "f.jsonl"))
    assert record["verdict"] == "rejected"
    assert record["reasons"] == ["metamorphic: reversal property violated on 2 hidden inputs"]


def _forecast_record(ledger, task_id, p, accepted, generator="g1"):
    return ledger.append(
        {
            "kind": "candidate_evaluation",
            "verdict": "accepted" if accepted else "rejected",
            "reasons": [],
            "novel": False,
            "class": "participant",
            "task": {"id": task_id, "digest": "d"},
            "candidate": {"sha256": "c", "parent_sha256": None},
            "project": {"id": "aether_genesis", "sha": "a" * 40},
            "generator": {"kind": "search", "name": generator},
            "evaluator": {},
            "prediction": {"p_accept": p},
        }
    )


def test_calibration_is_split_by_class_level_and_generator(tmp_path):
    ledger = evidence.Ledger(tmp_path / "e.jsonl")
    _forecast_record(ledger, "unique_sorted", 0.9, True)
    _forecast_record(ledger, "unique_sorted", 0.2, False)
    _forecast_record(ledger, "window_max_sum_l0", 0.8, False)
    _forecast_record(ledger, "window_max_sum_l1", 0.6, True, generator="g2")
    _forecast_record(ledger, "lis_length", 0.5, True, generator="g2")
    result = compare.build(ledger)
    assert result["schema"] == "lab-compare@4"
    calib = result["projects"]["aether_genesis"]["calibration"]
    assert set(calib["total"]["by_class"]) == {"speed", "window_max_sum", "solve"}
    assert set(calib["total"]["by_level"]) == {"window_max_sum_l0", "window_max_sum_l1"}
    speed = calib["total"]["by_class"]["speed"]
    assert speed["forecasts"] == 2 and speed["base_rate"] == 0.5 and speed["brier"] == 0.025 and speed["skill"] == 0.9
    assert set(calib["by_generator"]) == {"g1", "g2"}
    assert calib["by_generator"]["g2"]["by_class"]["solve"]["skill"] is None  # one outcome: no reference spread
    text = report.render({"lab_version": "x"}, result)
    assert "## Self-model calibration by task class and ladder level" in text
    assert "| aether_genesis | all | speed | 2 | 0.025 | 0.5 | 0.9 |" in text


def test_checkpoint_pins_head_and_detects_rewritten_history(tmp_path):
    ledger = evidence.Ledger(tmp_path / "e.jsonl")
    assert checkpoint.make(ledger, [])["head"] == evidence.GENESIS
    _forecast_record(ledger, "unique_sorted", 0.5, True)
    first = checkpoint.make(ledger, [])
    assert first["records"] == 1 and first["head"] == ledger.head() and first["schema"] == "lab-checkpoint@1"
    _forecast_record(ledger, "unique_sorted", 0.5, False)
    second = checkpoint.make(ledger, [first])  # appending keeps continuity
    assert second["records"] == 2 and second["checked_earlier_checkpoints"] == 1
    rewritten = evidence.Ledger(tmp_path / "r.jsonl")
    _forecast_record(rewritten, "unique_sorted", 0.4, True)  # a different, internally valid chain
    _forecast_record(rewritten, "unique_sorted", 0.5, False)
    with pytest.raises(checkpoint.CheckpointError):
        checkpoint.make(rewritten, [first, second])


def test_checkpoint_cli_writes_and_refuses(tmp_path):
    ledger = evidence.Ledger(tmp_path / "e.jsonl")
    _forecast_record(ledger, "unique_sorted", 0.5, True)
    old = tmp_path / "old"
    assert checkpoint.main(["--ledger", str(ledger.path), "--checkpoints", str(old), "--out", str(old / "a.json")]) == 0
    tampered = json.loads((old / "a.json").read_text())
    tampered["head"] = "f" * 64
    (old / "b.json").write_text(json.dumps(tampered))
    assert (
        checkpoint.main(["--ledger", str(ledger.path), "--checkpoints", str(old), "--out", str(tmp_path / "c.json")])
        == 1
    )
    assert not (tmp_path / "c.json").exists()


def test_cycle_windows_are_written_next_to_compare(tmp_path):
    ledger = evidence.Ledger(tmp_path / "e.jsonl")
    _forecast_record(ledger, "unique_sorted", 0.9, True)
    first = next(iter(ledger.records()))["created_at"]
    cycles = tmp_path / "cycles.json"
    cycles.write_text(
        json.dumps(
            {
                "c9": {"start": "2000-01-01T00:00:00Z", "end": "2000-01-02T00:00:00Z"},
                "c10": {"start": first, "end": "2999-01-01T00:00:00Z"},
            }
        )
    )
    assert (
        compare.main(["--ledger", str(ledger.path), "--out", str(tmp_path / "compare.json"), "--cycles", str(cycles)])
        == 0
    )
    empty = json.loads((tmp_path / "compare-c9.json").read_text())
    full = json.loads((tmp_path / "compare-c10.json").read_text())
    assert empty["cycle"] == "c9" and empty["projects"] == {} and empty["until"] == "2000-01-02T00:00:00Z"
    assert full["participants"] == ["aether_genesis"]
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"../x": {"start": "", "end": ""}}))
    with pytest.raises(SystemExit):
        compare.main(["--ledger", str(ledger.path), "--out", str(tmp_path / "c.json"), "--cycles", str(bad)])


def test_committed_cycle_config_is_valid():
    from pathlib import Path

    cycles = json.loads((Path(__file__).resolve().parent.parent / "config" / "cycles.json").read_text())
    for name, cycle in cycles.items():
        assert name.startswith("c")
        if "end" in cycle:
            assert cycle["start"] < cycle["end"]
        else:  # count-based window (2026-12-18)
            rule = cycle["end_after_judged"]
            assert isinstance(rule["project"], str) and int(rule["count"]) > 0
