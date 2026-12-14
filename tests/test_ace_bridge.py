"""L4: ACE synthesizes lab candidates; only policy-conforming translations are submitted."""

import json

from polygon import ace_bridge, evaluate, evidence, submission, tasks


def test_ace_solves_the_tasks_its_dsl_can_express_and_reports_the_rest(tmp_path):
    report = ace_bridge.propose(tmp_path / "missing.jsonl", tmp_path / "out")
    rows = report["tasks"]
    assert rows["unique_sorted"]["program"] == "(sort (unique x))"
    assert rows["count_distinct"]["program"] == "(len (unique x))"
    assert set(rows) == set(tasks.REGISTRY)
    for path in (tmp_path / "out").glob("ace-*.json"):
        if path.name == "ace-report.json":
            continue
        parsed = submission.parse(json.loads(path.read_text()))
        assert parsed.generator["kind"] == "search" and parsed.generator["name"] == "ace-synthesizer"
        tasks.check_source(parsed.source, tasks.get(parsed.task_id))


def test_ace_candidates_are_correct_and_judged_once(tmp_path):
    out = tmp_path / "out"
    ace_bridge.propose(tmp_path / "missing.jsonl", out)
    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    sub = submission.parse(json.loads((out / "ace-count_distinct.json").read_text()))
    record = evaluate.evaluate(sub, ledger, measure=False)
    assert "correctness" not in " ".join(record["reasons"])  # correct on the hidden fixtures
    again = ace_bridge.propose(ledger.path, tmp_path / "out2")
    assert again["tasks"]["count_distinct"]["outcome"] == "already_judged"


def test_untranslatable_programs_are_not_forced():
    _, _, Call, Var, _ = ace_bridge._ace()
    program = Call("reverse", None, (Var("x"),))
    assert ace_bridge.to_python(program, tasks.get("unique_sorted")) is None
