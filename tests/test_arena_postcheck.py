from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "arena"))
import runner  # noqa: E402


def _tree(root, value: str) -> None:
    root.mkdir()
    target = root / "module.py"
    target.write_text(value, encoding="utf-8")
    row = {
        "path": "module.py",
        "bytes": target.stat().st_size,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    }
    (root / "MANIFEST.json").write_text(
        json.dumps({"files": [row], "total_bytes": row["bytes"]}),
        encoding="utf-8",
    )


def test_postcheck_binds_exact_trees_and_requires_both_streams(tmp_path, monkeypatch):
    baseline, candidate = tmp_path / "baseline", tmp_path / "candidate"
    _tree(baseline, "VALUE = 1\n")
    _tree(candidate, "VALUE = 2\n")
    monkeypatch.setattr(runner, "FAMILY", "reverse")
    monkeypatch.setattr(runner, "make_tasks", lambda *args: [1, 2])
    monkeypatch.setattr(
        runner,
        "score_twin",
        lambda tree, tasks: {
            "ok": True,
            "failed": 0,
            "score": (
                1.0
                if "2" in (tree / "module.py").read_text()
                else 0.0
            ),
        },
    )
    result = runner.postcheck_project(baseline, candidate, b"seed", 1, 2, 0.1)
    assert result["status"] == "verified"
    assert result["accepted"] is True
    assert result["baseline_tree_sha256"] != result["candidate_tree_sha256"]
    assert set(result["streams"]) == {"postcheck-anchor", "postcheck-fresh"}


def test_postcheck_fails_closed_on_missing_noise_or_stale_manifest(tmp_path, monkeypatch):
    baseline, candidate = tmp_path / "baseline", tmp_path / "candidate"
    _tree(baseline, "VALUE = 1\n")
    _tree(candidate, "VALUE = 2\n")
    monkeypatch.setattr(runner, "FAMILY", "reverse")
    missing_noise = runner.postcheck_project(baseline, candidate, b"seed", 1, 2, None)
    assert missing_noise["accepted"] is False
    (candidate / "module.py").write_text("VALUE = 3\n", encoding="utf-8")
    stale = runner.postcheck_project(baseline, candidate, b"seed", 1, 2, 0.1)
    assert stale["accepted"] is False
    assert stale["reason"].startswith("candidate:hash_mismatch")


def test_rollback_tree_restores_exact_baseline_digest(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    _tree(baseline, "VALUE = 1\n")
    _tree(candidate, "VALUE = 9\n")
    result = runner.rollback_tree(baseline, candidate)
    assert result["rollback_performed"] is True
    assert result["expected_tree_sha256"] == result["restored_tree_sha256"]
    assert (candidate / "module.py").read_text(encoding="utf-8") == "VALUE = 1\n"


def test_postcheck_cli_rolls_back_stale_candidate_and_writes_receipt(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    _tree(baseline, "VALUE = 1\n")
    _tree(candidate, "VALUE = 2\n")
    (candidate / "module.py").write_text("VALUE = 3\n", encoding="utf-8")
    output = tmp_path / "postcheck.json"
    code = runner.main([
        "--mode", "postcheck",
        "--family", "reverse",
        "--twin", str(candidate),
        "--baseline-twin", str(baseline),
        "--rollback-on-failure",
        "--config", str(tmp_path / "missing-config.json"),
        "--out", str(output),
        "--dev-seed",
    ])
    receipt = json.loads(output.read_text(encoding="utf-8"))
    assert code == 4
    assert receipt["accepted"] is False
    assert receipt["rollback_performed"] is True
    assert receipt["expected_tree_sha256"] == receipt["restored_tree_sha256"]


def test_score_project_tree_reports_imperfect_baseline_without_hiding_failures(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    twin = Path("twin")
    _tree(twin, "VALUE = 1\n")
    monkeypatch.setattr(runner, "FAMILY", "reverse")
    monkeypatch.setattr(runner, "make_tasks", lambda *args: [1, 2])
    monkeypatch.setattr(
        runner,
        "score_twin",
        lambda *_: {"ok": True, "failed": 2, "solved": 0, "score": -0.25},
    )
    result = runner.score_project_tree(twin, b"seed", 1, 2)
    assert result["status"] == "scored"
    assert result["failed"] == 2
    assert result["score"] == -0.25
