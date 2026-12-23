from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from ops.siie.evaluate_candidate import tree_digest, validate


def _fixture(tmp_path: Path):
    root = tmp_path / "candidate"
    root.mkdir()
    proposal_path = tmp_path / "proposal.json"
    data = b"value = 2\n"
    rows = [{"path": "pkg/module.py", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}]
    hashes = {"pkg/module.py": rows[0]["sha256"]}
    digest = tree_digest(hashes)
    manifest = {
        "schema": "siie-candidate-snapshot@1",
        "executor": "genesis",
        "twin": "twin_genesis",
        "target": "genesis",
        "package_id": "pkg-1",
        "task_id": "task-1",
        "repository": "ecooorg/Aether_Genesis",
        "source_commit": "a" * 40,
        "parent_tree_sha256": "b" * 64,
        "candidate_tree_sha256": digest,
        "total_bytes": len(data),
        "files": rows,
        "candidate_executed": False,
        "live_source_modified": False,
    }
    proposal = {
        "schema": "sei-tree-candidate@1",
        "executor": "genesis",
        "target": "genesis",
        "twin": "twin_genesis",
        "package_id": "pkg-1",
        "task_id": "task-1",
        "parent_tree_sha256": "b" * 64,
        "candidate_tree_sha256": digest,
    }
    (root / "pkg").mkdir()
    (root / "pkg" / "module.py").write_bytes(data)
    (root / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    (root / "RECEIPT.json").write_text(
        json.dumps({"status": "candidate_snapshot_prepared", "candidate_executed": False}),
        encoding="utf-8",
    )
    proposal_path.write_text(json.dumps(proposal), encoding="utf-8")
    return root, proposal_path


def test_independent_lab_static_verdict_does_not_execute_candidate(tmp_path):
    root, proposal = _fixture(tmp_path)
    verdict = validate(root, proposal)
    assert verdict["status"] == "VALIDATED_FOR_SANDBOX"
    assert verdict["candidate_executed"] is False
    assert verdict["behavioral_improvement_claimed"] is False
    assert verdict["files_checked"] == 1


def test_independent_lab_rejects_tampered_candidate_file(tmp_path):
    root, proposal = _fixture(tmp_path)
    (root / "pkg" / "module.py").write_text("value = 3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="candidate_file_digest_mismatch"):
        validate(root, proposal)


def test_independent_lab_rejects_executor_or_target_mismatch(tmp_path):
    root, proposal = _fixture(tmp_path)
    data = json.loads(proposal.read_text(encoding="utf-8"))
    data["executor"] = "reverse"
    proposal.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="candidate_executor_binding_invalid"):
        validate(root, proposal)
