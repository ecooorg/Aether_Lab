from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "arena"))
import receipt_continuity as monitor  # noqa: E402


def _target(root: Path, family: str) -> Path:
    root.mkdir()
    module = root / "module.py"
    module.write_text("VALUE = 1\n", encoding="utf-8")
    content = module.read_bytes()
    row = {"path": "module.py", "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
    repository = "ecooorg/Aether_Reverse" if family == "reverse" else "ecooorg/Aether_Genesis"
    manifest = {
        "schema": "arena-twin-manifest@1",
        "repository": repository,
        "source_commit": "a" * 40,
        "total_bytes": len(content),
        "files": [row],
    }
    (root / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    (root / "APPLIED.json").write_text(
        json.dumps({"schema": "twin-applied@1", "rounds": {}}), encoding="utf-8"
    )
    (root / "README.md").write_text("isolated receiver target\n", encoding="utf-8")
    return root


def _applied_case(tmp_path: Path, family: str = "reverse") -> tuple[Path, Path]:
    target = _target(tmp_path / family, family)
    data = tmp_path / "private"
    patch_dir = data / "arena" / "patches" / "S1"
    result_dir = data / "arena" / "results"
    patch_dir.mkdir(parents=True)
    result_dir.mkdir(parents=True)

    baseline_digest = monitor.tree_digest(target)
    patch_name = "candidate.json"
    patch = {
        "schema": "arena-patch@1",
        "twin": f"aether_{family}",
        "edits": [{"path": "module.py", "find": "VALUE = 1", "replace": "VALUE = 2"}],
    }
    patch_bytes = json.dumps(patch, sort_keys=True).encode("utf-8")
    (patch_dir / patch_name).write_bytes(patch_bytes)

    revision = "b" * 40
    version = "0.14.13"
    result = {
        "schema": "arena-result@1",
        "family": family,
        "evaluator_revision": revision,
        "evaluator_version": version,
        "patches": {patch_name: {"accepted": True, "gain_round": 0.2}},
    }
    result_bytes = json.dumps(result, sort_keys=True).encode("utf-8")
    (result_dir / f"round-{family}-S1.json").write_bytes(result_bytes)

    (target / "module.py").write_text("VALUE = 2\n", encoding="utf-8")
    module_bytes = (target / "module.py").read_bytes()
    manifest = json.loads((target / "MANIFEST.json").read_text(encoding="utf-8"))
    manifest["files"] = [{
        "path": "module.py",
        "bytes": len(module_bytes),
        "sha256": hashlib.sha256(module_bytes).hexdigest(),
    }]
    manifest["total_bytes"] = len(module_bytes)
    (target / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    candidate_digest = monitor.tree_digest(target)

    report = {
        "schema": "lab-postcheck@1",
        "status": "verified",
        "accepted": True,
        "family": family,
        "round_id": 123,
        "baseline_tree_sha256": baseline_digest,
        "candidate_tree_sha256": candidate_digest,
        "evaluator_revision": "c" * 40,
        "evaluator_version": version,
        "streams": {"postcheck-anchor": {"gain": 0.3}, "postcheck-fresh": {"gain": 0.4}},
    }
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    entry = {
        "round_stamp": "S1",
        "accepted": [patch_name],
        "outcome": "applied",
        "patch": patch_name,
        "gain_round": 0.2,
        "patch_sha256": hashlib.sha256(patch_bytes).hexdigest(),
        "lab_result_sha256": hashlib.sha256(result_bytes).hexdigest(),
        "baseline_tree_sha256": baseline_digest,
        "resulting_tree_sha256": candidate_digest,
        "tree_digest_schema": "aether-tree-sha256@1",
        "evaluator_revision": revision,
        "evaluator_version": version,
        "lab_postcheck": report,
        "lab_postcheck_sha256": hashlib.sha256(canonical).hexdigest(),
    }
    (target / "APPLIED.json").write_text(
        json.dumps({"schema": "twin-applied@1", "rounds": {"S1": entry}}), encoding="utf-8"
    )
    return target, data


def test_verifies_applied_patch_result_postcheck_and_tree_chain(tmp_path):
    target, data = _applied_case(tmp_path)
    result = monitor.verify_receiver("reverse", target, data)
    assert result["status"] == "green"
    assert result["applied_rounds"] == 1
    assert result["verified_rounds"] == 1


def test_rejects_tampered_private_patch(tmp_path):
    target, data = _applied_case(tmp_path)
    patch = data / "arena" / "patches" / "S1" / "candidate.json"
    patch.write_text("{}\n", encoding="utf-8")
    try:
        monitor.verify_receiver("reverse", target, data)
    except ValueError as error:
        assert "patch_sha256_mismatch" in str(error)
    else:
        raise AssertionError("tampered patch was accepted")


def test_rejects_tampered_independent_postcheck(tmp_path):
    target, data = _applied_case(tmp_path, "genesis")
    state_path = target / "APPLIED.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["rounds"]["S1"]["lab_postcheck"]["accepted"] = False
    state_path.write_text(json.dumps(state), encoding="utf-8")
    try:
        monitor.verify_receiver("genesis", target, data)
    except ValueError as error:
        assert "independent_postcheck_invalid" in str(error) or "postcheck_sha256_mismatch" in str(error)
    else:
        raise AssertionError("tampered post-check was accepted")


def test_reports_legacy_non_applied_rounds_without_promoting_them(tmp_path):
    target = _target(tmp_path / "legacy", "genesis")
    state = {"schema": "twin-applied@1", "rounds": {"old": {"accepted": [], "outcome": "none_accepted"}}}
    (target / "APPLIED.json").write_text(json.dumps(state), encoding="utf-8")
    result = monitor.verify_receiver("genesis", target, tmp_path)
    assert result["status"] == "green"
    assert result["legacy_noop_rounds"] == 1
    assert result["applied_rounds"] == 0


def test_rejects_manifest_bound_to_the_wrong_receiver(tmp_path):
    target = _target(tmp_path / "wrong", "reverse")
    try:
        monitor.verify_receiver("genesis", target, tmp_path)
    except ValueError as error:
        assert "target_manifest_source_binding_invalid" in str(error)
    else:
        raise AssertionError("cross-receiver manifest was accepted")


def test_rejects_current_tree_drift_after_applied_receipt(tmp_path):
    target, data = _applied_case(tmp_path)
    (target / "module.py").write_text("VALUE = 3\n", encoding="utf-8")
    try:
        monitor.verify_receiver("reverse", target, data)
    except ValueError as error:
        assert (
            "target_manifest_file_digest_mismatch" in str(error)
            or "current_tree_does_not_match_latest_receipt" in str(error)
        )
    else:
        raise AssertionError("drifted target tree was accepted")
