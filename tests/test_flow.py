"""0.11.0: flow guard, cycle validity, public properties and speed examples in tasks.json."""

import json
from datetime import UTC, datetime, timedelta

from polygon import compare, evidence, export, flowguard, metamorphic, tasks


def _record(ledger, project, verdict="rejected", klass="participant"):
    return ledger.append(
        {
            "kind": "candidate_evaluation",
            "verdict": verdict,
            "reasons": [],
            "novel": False,
            "class": klass,
            "task": {"id": "unique_sorted", "digest": "d"},
            "candidate": {"sha256": "c", "parent_sha256": None},
            "project": {"id": project, "sha": "a" * 40},
            "generator": {"kind": "search"},
            "evaluator": {},
        }
    )


def _cycle(now, hours=24):
    start = (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = (now + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"c9": {"start": start, "end": end}}


def test_flowguard_passes_only_with_fresh_judged_records_and_the_cycle_file(tmp_path):
    ledger = evidence.Ledger(tmp_path / "evidence.jsonl")
    now = datetime.now(UTC)
    cycles = _cycle(now)
    records = lambda: list(ledger.records())  # noqa: E731
    problems = flowguard.check(records(), ["a", "b"], cycles, tmp_path, now)
    assert any("a: no judged record" in p for p in problems) and any("compare-c9.json" in p for p in problems)
    _record(ledger, "a")
    _record(ledger, "b", verdict="failed")  # a failed run is not evidence
    (tmp_path / "compare-c9.json").write_text("{}")
    assert flowguard.check(records(), ["a", "b"], cycles, tmp_path, now) == ["b: no judged record in the ledger"]
    _record(ledger, "b", verdict="accepted")
    assert flowguard.check(records(), ["a", "b"], cycles, tmp_path, now) == []
    later = now + timedelta(hours=4)
    stale = flowguard.check(records(), ["a", "b"], cycles, tmp_path, later)
    assert len(stale) == 2 and all("min old" in p for p in stale)
    assert (
        flowguard.check(
            records(), ["a"], {"c9": {"start": "2000-01-01T00:00:00Z", "end": "2000-01-02T00:00:00Z"}}, tmp_path, now
        )
        == []
    )


def test_flowguard_cli_report_and_exit_code(tmp_path):
    ledger_dir = tmp_path / "ledger"
    ledger_dir.mkdir()
    projects = tmp_path / "projects.json"
    projects.write_text(json.dumps({"projects": {"a": {"role": "participant"}, "lab": {"role": "research"}}}))
    cycles = tmp_path / "cycles.json"
    cycles.write_text(json.dumps(_cycle(datetime.now(UTC))))
    args = [
        "--ledger-dir",
        str(ledger_dir),
        "--projects",
        str(projects),
        "--cycles",
        str(cycles),
        "--out",
        str(tmp_path / "r.md"),
    ]
    assert flowguard.main(args) == 1 and "PROBLEM: a:" in (tmp_path / "r.md").read_text()
    _record(evidence.Ledger(ledger_dir / "evidence.jsonl"), "a")
    (ledger_dir / "compare-c9.json").write_text("{}")
    assert flowguard.main(args) == 0


def test_cycle_validity_uses_the_preregistered_minimums(tmp_path):
    ledger = evidence.Ledger(tmp_path / "e.jsonl")
    for _ in range(3):
        _record(ledger, "a")
    _record(ledger, "b", verdict="accepted")
    _record(ledger, "b", verdict="failed")
    _record(ledger, "lab", klass="research")
    cycle = {
        "start": "2000-01-01T00:00:00Z",
        "end": "2999-01-01T00:00:00Z",
        "criteria": {"min_hours_with_judged_records": 1, "min_judged_attempts": 2},
    }
    result = compare.validity(ledger, cycle)
    assert result["participants"]["a"] == {"hours_with_judged_records": 1, "judged_attempts": 3, "meets_minimums": True}
    assert result["participants"]["b"]["judged_attempts"] == 1 and not result["valid_for_ranking"]
    assert "lab" not in result["participants"]
    _record(ledger, "b")
    assert compare.validity(ledger, cycle)["valid_for_ranking"]


def test_committed_cycle_has_criteria_and_questions():
    from pathlib import Path

    cycle = json.loads((Path(__file__).resolve().parent.parent / "config" / "cycles.json").read_text())["c5.1"]
    assert cycle["criteria"]["min_hours_with_judged_records"] == 18 and cycle["criteria"]["min_judged_attempts"] == 100
    assert len(cycle["questions"]) == 3


def test_tasks_json_lists_properties_and_public_speed_examples():
    published = export.build()["tasks"]
    for task_id, task in published.items():
        assert task["properties"] == list(metamorphic.properties(task_id))
        assert task["examples"], task_id
        reference = tasks.get(task_id).reference
        for example in task["examples"]:
            assert reference(list(example["input"])) == example["output"]
    assert published["count_distinct"]["examples"][1]["input"] == [5, 5, 1, 2, 5]
    assert tasks.get("count_distinct").digest() == "41e28d600a65f59bf966cd4267c0708ecf34d9059da2324f8100b8e1a19da528"


def test_tasks_json_publishes_the_exact_syntax_allowlists():
    import ast

    from polygon import export, solve_tasks, tasks

    for task_id, row in export.build()["tasks"].items():
        solve = tasks.REGISTRY[task_id].kind == "solve"
        allowed = solve_tasks.NODES if solve else tasks.BASE_NODES
        assert {getattr(ast, name) for name in row["policy"]["nodes"]} == set(allowed)
        assert set(row["policy"]["attributes"]) == (set(solve_tasks.METHODS) if solve else set())
