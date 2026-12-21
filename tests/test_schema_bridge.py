import json

from polygon import export, normalize, schema_bridge, schema_programs, submission


def _offered():
    return export.build([])["tasks"]


def test_every_planned_program_passes_policy_examples_and_properties():
    offered = _offered()
    picks = schema_bridge.plan(offered, {}, 12)
    assert picks, "the schema library should cover at least one published task"
    for task_id, source, schema in picks:
        task = offered[task_id]
        assert schema_programs.policy_ok(source, task)
        closures = {src: fn for name, (src, fn) in schema_programs.programs(task) if name == schema}
        assert schema_bridge.consistent(closures[source], task)


def test_never_replans_a_judged_structure_and_round_robins_over_tasks():
    offered = _offered()
    first = schema_bridge.plan(offered, {}, 4)
    judged = {}
    for task_id, source, _ in first:
        judged.setdefault(task_id, set()).add(normalize.structure_digest(source))
    second = schema_bridge.plan(offered, judged, 4)

    def keys(picks):
        return {(task, normalize.structure_digest(source)) for task, source, _ in picks}

    assert not keys(first) & keys(second)
    assert len({t for t, _, _ in first}) == len(first)


def test_consistent_rejects_wrong_or_crashing_closures():
    task = {"examples": [{"input": [1, 2, 2], "output": 2}], "properties": ["permutation"]}
    assert schema_bridge.consistent(lambda v: len(set(v)), task)
    assert not schema_bridge.consistent(lambda v: len(v), task)
    assert not schema_bridge.consistent(lambda v: v[0] + 1, {"examples": [{"input": [1], "output": 2}]})
    assert not schema_bridge.consistent(lambda v: 0, {"examples": []})


def test_propose_writes_parseable_lab_research_submissions(tmp_path):
    report = schema_bridge.propose(tmp_path / "missing.jsonl", tmp_path / "out", count=3)
    files = sorted((tmp_path / "out").glob("schema-0*.json"))
    assert len(files) == len(report["submitted"]) == 3
    for path in files:
        document = json.loads(path.read_text())
        submission.parse(document)
        assert document["project"] == "lab"
        assert document["generator"]["kind"] == "search" and document["generator"]["name"] == "lab-schema-search"


def test_c6_windows_are_preregistered_and_ordered():
    from pathlib import Path

    cycles = json.loads((Path(__file__).resolve().parent.parent / "config" / "cycles.json").read_text())
    assert cycles["c6.0"]["end"] < cycles["c6.1"]["start"]
    assert cycles["c6.1"]["end_after_judged"] == {"project": "aether_reverse", "count": 294}
    assert len(cycles["c6.1"]["questions"]) == 4


def test_count_based_cycle_ends_after_the_nth_judged_record_and_flowguard_follows_it(tmp_path):
    from datetime import UTC, datetime

    from polygon import compare, flowguard

    class FakeLedger:
        def __init__(self, records):
            self._records = records

        def records(self):
            return iter(self._records)

    def rec(ts, project="aether_reverse", verdict="accepted"):
        return {
            "created_at": ts,
            "class": "participant",
            "project": {"id": project},
            "verdict": verdict,
            "task": {"id": "t"},
            "candidate": {},
            "generator": {"kind": "llm"},
        }

    cycle = {"start": "2026-12-18T14:00:00Z", "end_after_judged": {"project": "aether_reverse", "count": 2}}
    records = [
        rec("2026-12-18T13:00:00Z"),
        rec("2026-12-18T15:00:00Z"),
        rec("2026-12-18T15:30:00Z", verdict="pending"),
        rec("2026-12-18T16:00:00Z", project="aether_genesis"),
    ]
    assert compare.resolve_end(FakeLedger(records), cycle) == (compare.FAR_END, False)
    records.append(rec("2026-12-18T17:00:00Z"))
    end, complete = compare.resolve_end(FakeLedger(records), cycle)
    assert complete and end.startswith("2026-12-18T17:00:00Z") and "2026-12-18T17:00:00Z" < end
    now = datetime(2026, 12, 19, tzinfo=UTC)
    assert "c" in flowguard.active_cycles({"c": cycle}, now, tmp_path)
    (tmp_path / "compare-c.json").write_text(json.dumps({"complete": True}))
    assert flowguard.active_cycles({"c": cycle}, now, tmp_path) == {}
