"""L4: ACE synthesizes lab candidates; only policy-conforming translations are submitted."""

import json

from polygon import ace_bridge, evaluate, evidence, submission, tasks


def test_ace_solves_the_tasks_its_dsl_can_express_and_reports_the_rest(tmp_path):
    report = ace_bridge.propose(tmp_path / "missing.jsonl", tmp_path / "out")
    rows = report["tasks"]
    assert rows["unique_sorted"]["program"] == "(sort (unique x))"
    assert rows["count_distinct"]["program"] == "(len (unique x))"
    assert set(rows) == tasks.open_ids([])  # only offered tasks (0.7.0: locked ladder levels are not attempted)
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


def test_ace_library_ab_drops_heldout_skills_and_their_dependants(tmp_path):
    from polygon import ace_ab

    _, _, _, SkillRegistry, _ = ace_ab._modules()
    skills = tmp_path / "skills"
    skills.mkdir()

    def skill(skill_id, program, depends=()):
        body = {
            "skill_id": skill_id,
            "version": 1,
            "program": program,
            "input_types": ["list"],
            "output_type": "list",
            "task_family": "f",
            "task_name": skill_id,
            "preconditions": {},
            "postconditions": [],
            "limitations": [],
            "training_examples": [],
            "holdout": {},
            "counterexamples": [],
            "status": "verified",
            "evidence": {},
            "cost": {},
            "depends_on": list(depends),
        }
        (skills / f"{skill_id}.json").write_text(json.dumps(body))

    skill("count_distinct", "(unique x)")
    skill("uses_it", "(sort (@count_distinct x))", ["count_distinct"])
    skill("free", "(reverse x)")
    registry = ace_ab.load_library(tmp_path, {"count_distinct"})
    assert set(registry.skills) == {"free"}
    summary = ace_ab.summarize(
        [
            {"arm": "none", "learned": 3, "false_accepted": 0, "candidates": 10, "seconds": 1.0},
            {"arm": "none", "learned": 1, "false_accepted": 0, "candidates": 10, "seconds": 1.0},
        ]
    )
    assert summary["arms"]["none"]["learned_per_run"] == 2.0
    assert SkillRegistry


def test_an_unchanged_search_is_not_repeated(tmp_path, monkeypatch):
    monkeypatch.setattr(ace_bridge, "MAX_CANDIDATES", 200)
    ledger, seen = tmp_path / "missing.jsonl", tmp_path / "ace-search.json"
    first = ace_bridge.propose(ledger, tmp_path / "a")
    ace_bridge.remember(tmp_path / "a" / "ace-report.json", seen)
    ace_bridge.remember(tmp_path / "absent.json", seen)  # a failed search step leaves the memory as it is
    known = json.loads(seen.read_text())
    assert set(known) == set(first["tasks"])
    again = ace_bridge.propose(ledger, tmp_path / "b", known)
    assert {row["status"] for row in again["tasks"].values()} == {"unchanged"}
    monkeypatch.setattr(ace_bridge, "MAX_CANDIDATES", 201)  # another budget is another search
    assert ace_bridge.search_key(tasks.get("unique_sorted")) != known["unique_sorted"]
