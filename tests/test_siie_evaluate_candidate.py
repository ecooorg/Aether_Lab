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
    parent_data = b"value = 1\\n"
    parent_files = {"pkg/module.py": hashlib.sha256(parent_data).hexdigest()}
    parent_tree = tree_digest(parent_files)
    manifest = {
        "schema": "siie-candidate-snapshot@1",
        "executor": "genesis",
        "twin": "twin_genesis",
        "target": "genesis",
        "package_id": "pkg-1",
        "task_id": "task-1",
        "repository": "ecooorg/Aether_Genesis",
        "source_commit": "a" * 40,
        "parent_tree_sha256": parent_tree,
        "parent_files": parent_files,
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
        "parent_tree_sha256": parent_tree,
        "candidate_tree_sha256": digest,
        "changes": [{
            "operation": "update",
            "path": "pkg/module.py",
            "parent_sha256": parent_files["pkg/module.py"],
            "candidate_sha256": rows[0]["sha256"],
        }],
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


def test_unchanged_protected_baseline_files_are_allowed(tmp_path):
    root, proposal = _fixture(tmp_path)
    protected = b"project instructions\\n"
    protected_sha = hashlib.sha256(protected).hexdigest()
    (root / "AGENTS.md").write_bytes(protected)
    manifest = json.loads((root / "MANIFEST.json").read_text())
    manifest["files"].append({
        "path": "AGENTS.md", "bytes": len(protected), "sha256": protected_sha
    })
    manifest["parent_files"]["AGENTS.md"] = protected_sha
    manifest["parent_tree_sha256"] = tree_digest(manifest["parent_files"])
    manifest["total_bytes"] += len(protected)
    manifest["candidate_tree_sha256"] = tree_digest({
        row["path"]: row["sha256"] for row in manifest["files"]
    })
    proposal_data = json.loads(proposal.read_text())
    proposal_data["parent_tree_sha256"] = manifest["parent_tree_sha256"]
    proposal_data["candidate_tree_sha256"] = manifest["candidate_tree_sha256"]
    (root / "MANIFEST.json").write_text(json.dumps(manifest))
    proposal.write_text(json.dumps(proposal_data))
    verdict = validate(root, proposal)
    assert verdict["status"] == "VALIDATED_FOR_SANDBOX"
    assert verdict["files_checked"] == 2


def test_protected_baseline_file_must_remain_unchanged(tmp_path):
    root, proposal = _fixture(tmp_path)
    protected = b"project instructions\\n"
    original_sha = hashlib.sha256(protected).hexdigest()
    (root / "AGENTS.md").write_bytes(protected)
    manifest = json.loads((root / "MANIFEST.json").read_text())
    changed = b"tampered instructions\\n"
    changed_sha = hashlib.sha256(changed).hexdigest()
    (root / "AGENTS.md").write_bytes(changed)
    manifest["files"].append({
        "path": "AGENTS.md", "bytes": len(changed), "sha256": changed_sha
    })
    manifest["parent_files"]["AGENTS.md"] = original_sha
    manifest["parent_tree_sha256"] = tree_digest(manifest["parent_files"])
    manifest["total_bytes"] += len(changed)
    manifest["candidate_tree_sha256"] = tree_digest({
        row["path"]: row["sha256"] for row in manifest["files"]
    })
    proposal_data = json.loads(proposal.read_text())
    proposal_data["parent_tree_sha256"] = manifest["parent_tree_sha256"]
    proposal_data["candidate_tree_sha256"] = manifest["candidate_tree_sha256"]
    (root / "MANIFEST.json").write_text(json.dumps(manifest))
    proposal.write_text(json.dumps(proposal_data))
    with pytest.raises(ValueError, match="protected_baseline_file_changed"):
        validate(root, proposal)


def test_proposal_cannot_modify_protected_baseline_file(tmp_path):
    root, proposal = _fixture(tmp_path)
    data = json.loads(proposal.read_text())
    data["changes"].append({
        "operation": "update",
        "path": "AGENTS.md",
        "parent_sha256": "a" * 64,
        "candidate_sha256": "b" * 64,
    })
    proposal.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="protected_candidate_path"):
        validate(root, proposal)
