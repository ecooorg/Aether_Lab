"""End to end (audit 2026-12-14): project branch -> collect -> evaluate -> publish -> compare -> report."""

import hashlib
import json

from polygon import collect, compare, curriculum, evaluate, evidence, export, publish, report, status, submission

FAST = "def count_distinct(values):\n    return len(set(values))\n"


def project_file(folder, project, sha="b" * 40, source=FAST, task="count_distinct", kind="search", name="x.json"):
    folder.mkdir(parents=True, exist_ok=True)
    document = {
        "schema": submission.SCHEMA,
        "project": project,
        "project_sha": sha,
        "task": task,
        "source": source,
        "generator": {"kind": kind, "name": f"{project}-gen"},
        "prediction": {"p_accept": 0.6},
    }
    (folder / name).write_text(json.dumps(document))


def test_the_whole_pipeline_from_a_project_branch_to_the_report(tmp_path):
    projects = tmp_path / "projects"
    project_file(projects / "aether_genesis" / "submissions", "aether_genesis")
    project_file(projects / "aether_genesis" / "submissions", "aether_genesis", sha="c" * 40, name="ghost.json")
    # aether_reverse has no branch at all
    out = tmp_path / "intake"
    report_data = collect.collect(
        projects, tmp_path / "intake.json", out, cap=6, verify=lambda repo, sha: sha == "b" * 40
    )
    assert report_data["status"] == {"aether_reverse": "branch_missing", "aether_genesis": "taken"}
    assert any("not in the history of main" in reason for reason in report_data["invalid"]["aether_genesis"])
    files = sorted(out.glob("project-*.json"))
    assert len(files) == 1
    fresh = evidence.Ledger(tmp_path / "fresh.jsonl")
    record = evaluate.evaluate(submission.parse(json.loads(files[0].read_text())), fresh)
    assert record["verdict"] == "accepted" and record["class"] == "participant"
    assert record["provenance"]["commit_verified"] is True and record["provenance"]["repository"].endswith("Genesis")
    assert record["environment"]["python"] and "not formally verified" in record["fixtures"]["validation"]
    assert set(record["benchmark"]["sets"]) == {"dense_duplicates", "mixed", "mostly_unique", "descending"}
    sources = tmp_path / "sources" / "count_distinct"
    sources.mkdir(parents=True)
    (sources / f"{hashlib.sha256(FAST.encode()).hexdigest()}.py").write_text(FAST)
    published = tmp_path / "evidence.jsonl"
    assert publish.merge(tmp_path / "none.jsonl", fresh.path, published) == 1
    assert publish.store_sources(published, tmp_path / "sources", tmp_path / "candidates") == 1
    collect.merge_intake(tmp_path / "intake.json", report_data)
    assert json.loads((tmp_path / "intake.json").read_text())["last_status"]["aether_reverse"] == "branch_missing"
    ledger = evidence.Ledger(published)
    result = compare.build(ledger)
    assert result["projects"]["aether_genesis"]["class"] == "participant"
    assert "| aether_genesis |" in report.render(status.build(ledger), result, export.build(list(ledger.records())))


def test_controls_are_never_novel_never_rank_and_never_open_a_level(tmp_path):
    ledger = evidence.Ledger(tmp_path / "l.jsonl")
    control = submission.parse(
        {
            "schema": submission.SCHEMA,
            "project": "lab",
            "project_sha": "a" * 40,
            "task": "count_distinct",
            "source": FAST,
            "generator": {"kind": "reference"},
        }
    )
    first = evaluate.evaluate(control, ledger)
    participant = submission.parse(
        {
            "schema": submission.SCHEMA,
            "project": "aether_reverse",
            "project_sha": "a" * 40,
            "task": "count_distinct",
            "source": FAST,
            "generator": {"kind": "model"},
        }
    )
    second = evaluate.evaluate(participant, ledger)
    assert (first["class"], first["novel"]) == ("control", False)
    assert (second["class"], second["novel"]) == ("participant", True)  # the control did not take its novelty
    level = {
        "project": {"id": "lab"},
        "task": {"id": "kth_distinct_l0"},
        "verdict": "accepted",
        "generator": {"kind": "reference"},
    }
    assert "kth_distinct_l1" not in curriculum.unlocked([level])
    assert "control" not in {p.get("class") for p in compare.build(ledger)["projects"].values()} or compare.build(
        ledger
    )["participants"] == ["aether_reverse"]


def test_root_operations_scripts_are_the_tested_cognitive_copies():
    """The root health check and log archiver are byte-identical to cognitive/'s, whose own tests run in CI."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    pairs = (
        ("scripts/health_check.py", "cognitive/scripts/health_check.py"),
        (".github/scripts/archive_workflow_logs.py", "cognitive/.github/scripts/archive_workflow_logs.py"),
    )
    for here, there in pairs:
        assert (root / here).read_bytes() == (root / there).read_bytes(), here


def test_unreachable_github_defers_a_file_instead_of_skipping_the_check(tmp_path):
    projects = tmp_path / "projects"
    project_file(projects / "aether_genesis" / "submissions", "aether_genesis")
    first = collect.collect(projects, tmp_path / "intake.json", tmp_path / "a", cap=6, verify=lambda r, s: None)
    assert first["taken"]["aether_genesis"] == [] and not list((tmp_path / "a").glob("project-*.json"))
    collect.merge_intake(tmp_path / "intake.json", first)
    second = collect.collect(projects, tmp_path / "intake.json", tmp_path / "b", cap=6, verify=lambda r, s: True)
    assert len(second["taken"]["aether_genesis"]) == 1  # retried and taken once GitHub answers


def test_manual_intake_discards_claimed_provenance_and_verifies_participants(tmp_path):
    path = tmp_path / "s.json"
    document = {
        "schema": submission.SCHEMA,
        "project": "aether_reverse",
        "project_sha": "d" * 40,
        "task": "count_distinct",
        "source": FAST,
        "generator": {"kind": "model"},
        "provenance": {"repository": "x/y", "ref": "main", "commit_verified": True},
    }
    path.write_text(json.dumps(document))
    assert collect.verify_manual(path, verify=lambda r, s: None).startswith("commit not verified")
    path.write_text(json.dumps(document))
    assert collect.verify_manual(path, verify=lambda r, s: True) == ""
    written = json.loads(path.read_text())
    assert written["provenance"]["repository"] == "ecooorg/Aether_Reverse"
    lab = dict(document, project="lab", generator={"kind": "reference"})
    path.write_text(json.dumps(lab))
    assert collect.verify_manual(path, verify=lambda r, s: False) == "" and "provenance" not in json.loads(
        path.read_text()
    )


def test_audit_followups_on_validation_and_storage(tmp_path):
    import pytest

    base = {
        "schema": submission.SCHEMA,
        "project": "lab",
        "project_sha": "a" * 40,
        "task": "count_distinct",
        "source": FAST,
    }
    for cost in ({"tokens": float("inf")}, {"seconds": float("nan")}, {"requests": 1.5}, {"tokens": 2.0}):
        with pytest.raises(submission.SubmissionError):
            submission.parse(dict(base, generator={"kind": "model", "cost": cost}))
    with pytest.raises(submission.SubmissionError):
        submission.parse(dict(base, generator={"kind": "model"}, prediction={"p_accept": float("nan")}))
    submission.parse(dict(base, generator={"kind": "model", "cost": {"requests": 2, "tokens": 10, "seconds": 0.5}}))
    # historical controls marked novel are not counted as novel
    old = {"project": {"id": "lab"}, "generator": {"kind": "reference"}, "verdict": "accepted", "novel": True}
    assert evidence.counts_as_novel(old) is False
    # oversized files are refused before they are read
    projects = tmp_path / "projects" / "aether_genesis" / "submissions"
    projects.mkdir(parents=True)
    (projects / "big.json").write_text("{" + " " * (collect.MAX_FILE_BYTES + 10) + "}")
    result = collect.collect(
        tmp_path / "projects", tmp_path / "i.json", tmp_path / "o", cap=5, verify=lambda r, s: True
    )
    assert any("larger than" in r for r in result["invalid"]["aether_genesis"])
    # file_sha256 means the received bytes in both intake paths
    path = tmp_path / "m.json"
    raw = json.dumps({**base, "project": "aether_reverse", "generator": {"kind": "model"}}, indent=3).encode()
    path.write_bytes(raw)
    assert collect.verify_manual(path, verify=lambda r, s: True) == ""
    assert json.loads(path.read_text())["provenance"]["file_sha256"] == hashlib.sha256(raw).hexdigest()
    # a corrupted stored source is detected and replaced
    published = tmp_path / "e.jsonl"
    ledger = evidence.Ledger(published)
    evaluate.evaluate(submission.parse(dict(base, generator={"kind": "model"})), ledger)
    record = next(ledger.records())
    assert record["verdict"] == "accepted"
    digest = record["candidate"]["sha256"]
    stored = tmp_path / "candidates" / "count_distinct" / f"{digest}.py"
    stored.parent.mkdir(parents=True)
    stored.write_text("tampered")
    (tmp_path / "src" / "count_distinct").mkdir(parents=True)
    (tmp_path / "src" / "count_distinct" / f"{digest}.py").write_text(FAST)
    assert publish.store_sources(published, tmp_path / "src", tmp_path / "candidates") == 1
    assert stored.read_text() == FAST
