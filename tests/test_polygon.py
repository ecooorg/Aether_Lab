"""Lab polygon: tasks, trust policy, evaluation and the evidence ledger."""

import json

import pytest

from polygon import evaluate, evidence, submission, tasks

FAST = "def unique_sorted(values):\n    return sorted(set(values))\n"
WRONG = "def unique_sorted(values):\n    return list(values)\n"
SHA = "a" * 40


def sub(source=FAST, project="aether_reverse", kind="model", task="unique_sorted"):
    return submission.parse(
        {
            "schema": submission.SCHEMA,
            "project": project,
            "project_sha": SHA,
            "task": task,
            "source": source,
            "generator": {"kind": kind, "name": "test"},
        }
    )


@pytest.mark.parametrize("task_id", sorted(t.id for t in tasks.REGISTRY.values() if t.kind == "speed"))
def test_every_baseline_passes_its_own_policy_and_matches_the_reference(task_id):
    task = tasks.get(task_id)
    function = tasks.load(task.baseline_source(), task)
    for values in ([], [3, 1, 3, 2, 1], [0, -1, 5, 0], list(range(30, -1, -1)) + [4, 4]):
        assert function(list(values)) == task.reference(list(values))
    assert len(task.digest()) == 64


def test_no_two_tasks_have_the_same_behaviour():
    import random

    rng = random.Random(3)
    probes = [[], [3, 1, 3, 2, 1], [5, 5, 1, 2, 2, 9], [4, 3, 2, 1]] + [
        [rng.randint(-12, 12) for _ in range(rng.randint(0, 25))] for _ in range(60)
    ]
    seen = {tuple(repr(t.reference(list(p))) for p in probes) for t in tasks.REGISTRY.values()}
    assert len(seen) == len(tasks.REGISTRY)


def test_policy_rejects_imports_and_foreign_names_without_running_them():
    task = tasks.get("unique_sorted")
    for bad in (
        "import os\ndef unique_sorted(values):\n    return values\n",
        "def unique_sorted(values):\n    return open('x')\n",
        "def other(values):\n    return values\n",
        "def unique_sorted(values):\n  return [v for v in values]\n",
        "not python (",
    ):
        with pytest.raises(tasks.PolicyError):
            tasks.check_source(bad, task)


def test_contract_refuses_malformed_submissions():
    good = {
        "schema": submission.SCHEMA,
        "project": "aether_genesis",
        "project_sha": SHA,
        "task": "unique_sorted",
        "source": FAST,
        "generator": {"kind": "search"},
    }
    submission.parse(good)
    for change in (
        {"project": "other"},
        {"project_sha": "abc"},
        {"task": "nope"},
        {"generator": {"kind": "x"}},
        {"extra": 1},
        {"schema": "v0"},
        {"parent_sha256": "zz"},
    ):
        with pytest.raises(submission.SubmissionError):
            submission.parse({**good, **change})


def test_genesis_model_candidates_are_refused_and_never_executed(tmp_path, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("must not execute")

    monkeypatch.setattr(evaluate.isolation, "run_child", boom)
    record = evaluate.evaluate(sub(project="aether_genesis", kind="model"), evidence.Ledger(tmp_path / "l.jsonl"))
    assert record["verdict"] == "refused" and not record["novel"]


def test_a_wrong_candidate_is_rejected_by_the_parent_side_reference(tmp_path):
    record = evaluate.evaluate(sub(WRONG), evidence.Ledger(tmp_path / "l.jsonl"), measure=False)
    assert record["verdict"] == "rejected" and "correctness" in record["reasons"][0]


def test_a_faster_candidate_is_accepted_once_as_novel_then_as_a_replay(tmp_path):
    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    first = evaluate.evaluate(sub(), ledger)
    assert first["verdict"] == "accepted", first["reasons"]
    again = evaluate.evaluate(sub(project="aether_genesis", kind="search"), ledger)
    assert again["verdict"] == "accepted" and first["novel"] and not again["novel"]
    assert ledger.verify() == 2
    table = ledger.summary()
    assert table["aether_reverse"]["unique_sorted"]["novel"] == 1
    assert table["aether_genesis"]["unique_sorted"]["novel"] == 0


def test_the_ledger_detects_tampering(tmp_path):
    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    evaluate.evaluate(sub(WRONG), ledger, measure=False)
    evaluate.evaluate(sub(WRONG), ledger, measure=False)
    lines = ledger.path.read_text().splitlines()
    record = json.loads(lines[0])
    record["verdict"] = "accepted"
    ledger.path.write_text(json.dumps(record) + "\n" + lines[1] + "\n")
    with pytest.raises(evidence.EvidenceError):
        ledger.verify()
    ledger.path.write_text(lines[1] + "\n")
    with pytest.raises(evidence.EvidenceError):
        ledger.verify()  # a removed head breaks the chain


def test_status_counts_novel_per_project(tmp_path):
    from polygon import status

    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    evaluate.evaluate(sub(WRONG), ledger, measure=False)
    evaluate.evaluate(sub(project="aether_genesis", kind="model"), ledger)
    result = status.build(ledger)
    assert result["records"] == 2
    assert result["totals"]["aether_reverse"]["attempts"] == 1
    assert result["totals"]["aether_genesis"]["refused"] == 1


def test_publication_rechains_fresh_records_and_decides_novelty_once(tmp_path):
    from polygon import publish

    published, out = tmp_path / "published.jsonl", tmp_path / "out.jsonl"
    first = evidence.Ledger(tmp_path / "a.jsonl")
    second = evidence.Ledger(tmp_path / "b.jsonl")
    evaluate.evaluate(sub(), first)  # two independent jobs accept the same candidate
    evaluate.evaluate(sub(project="aether_genesis", kind="search"), second)
    assert publish.merge(published, first.path, out) == 1
    out.replace(published)
    assert publish.merge(published, second.path, out) == 1
    records = list(evidence.Ledger(out).records())
    assert [r["novel"] for r in records] == [True, False]
    assert records[1]["created_at"] == next(second.records())["created_at"]
    assert evidence.Ledger(out).verify() == 2


def test_publication_refuses_a_tampered_fresh_ledger(tmp_path):
    from polygon import publish

    fresh = evidence.Ledger(tmp_path / "f.jsonl")
    evaluate.evaluate(sub(WRONG), fresh, measure=False)
    record = json.loads(fresh.path.read_text())
    record["verdict"] = "accepted"
    fresh.path.write_text(json.dumps(record) + "\n")
    with pytest.raises(evidence.EvidenceError):
        publish.merge(tmp_path / "p.jsonl", fresh.path, tmp_path / "o.jsonl")


def test_reference_examples_are_valid_submissions():
    from pathlib import Path

    files = sorted((Path(__file__).resolve().parents[1] / "examples").glob("reference_*.json"))
    assert files
    for path in files:
        parsed = submission.parse(json.loads(path.read_text()))
        assert parsed.generator["kind"] == "reference" and submission.may_execute(parsed)[0]
