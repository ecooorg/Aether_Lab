"""Arena runner tests: anchor determinism, patch validation, manifest check, empty round."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "arena"))
import anchor  # noqa: E402
import runner  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ops.continuity_monitor import verify_receipt  # noqa: E402

PREDICTOR = """PRIOR_STRENGTH = 2.0


def walk_forward(history):
    n = len(history)
    return {"scored": n, "brier_model": 0.2, "brier_base": 0.25 + 0.0 * PRIOR_STRENGTH,
            "fitness_mae_model": 0.1, "fitness_mae_base": 0.12}
"""


def make_twin(root: Path) -> Path:
    core = root / "aether" / "core"
    core.mkdir(parents=True)
    (root / "aether" / "__init__.py").write_text("", encoding="utf-8")
    (core / "__init__.py").write_text("", encoding="utf-8")
    (core / "outcome_predictor.py").write_text(PREDICTOR, encoding="utf-8")
    files = [
        {"path": str(p.relative_to(root)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in sorted(root.rglob("*.py"))
    ]
    (root / "MANIFEST.json").write_text(json.dumps({"files": files}), encoding="utf-8")
    return root


def test_anchor_is_deterministic_and_seed_dependent():
    a = anchor.reverse_tasks(anchor.DEV_SEED, "round", 3, 2)
    assert a == anchor.reverse_tasks(anchor.DEV_SEED, "round", 3, 2)
    assert a != anchor.reverse_tasks(anchor.derive_seed("x"), "round", 3, 2)
    assert anchor.derive_seed("x") != anchor.derive_seed("y")


def test_patch_validation(tmp_path):
    twin = make_twin(tmp_path / "twin")
    good = {
        "schema": "arena-patch@1",
        "twin": "aether_reverse",
        "edits": [
            {
                "path": "aether/core/outcome_predictor.py",
                "find": "PRIOR_STRENGTH = 2.0",
                "replace": "PRIOR_STRENGTH = 3.0",
            }
        ],
    }
    assert runner.apply_patch(twin, good, tmp_path / "ok") is None
    assert "3.0" in (tmp_path / "ok" / "aether/core/outcome_predictor.py").read_text()
    bad_path = {**good, "edits": [{"path": "../evil.py", "find": "a", "replace": "b"}]}
    assert runner.apply_patch(twin, bad_path, tmp_path / "bad1").startswith("path_not_in_twin")
    assert runner.apply_patch(twin, {"schema": "x"}, tmp_path / "bad2") == "bad_schema_or_twin"


def test_manifest_detects_tampering(tmp_path):
    twin = make_twin(tmp_path / "twin")
    assert runner.verify_manifest(twin) is None
    (twin / "aether" / "core" / "outcome_predictor.py").write_text("x = 1\n", encoding="utf-8")
    assert runner.verify_manifest(twin).startswith("hash_mismatch")


def test_empty_round_end_to_end(tmp_path):
    twin = make_twin(tmp_path / "twin")
    out = tmp_path / "result.json"
    assert runner.main(["--mode", "empty", "--twin", str(twin), "--dev-seed", "--out", str(out), "--tasks", "2"]) == 0
    data = json.loads(out.read_text())
    assert data["schema"] == "arena-result@1" and data["baseline"]["round"]["ok"]


def test_arena_workflow_skips_empty_patch_artifacts():
    workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "arena.yml").read_text(encoding="utf-8")
    assert 'if [ "$MODE" = "round" ] && compgen -G "arena-patches/all/*.json" > /dev/null; then' in workflow
    assert 'if compgen -G "result/patches/*.json" > /dev/null; then' in workflow
    assert "limit = 500 * 1024 * 1024" in workflow
    assert "500 MiB" in workflow
    config = json.loads((Path(__file__).resolve().parents[1] / "config" / "arena.json").read_text())
    assert config["twins"]["aether_reverse"]["path"] == "arena_target/"
    assert config["twins"]["aether_genesis"]["path"] == "arena_target/"

def test_tree_digest_excludes_applied_receipt(tmp_path):
    twin = make_twin(tmp_path / "twin")
    before = runner._tree_digest(twin)
    (twin / "APPLIED.json").write_text('{"rounds": {}}\\n', encoding="utf-8")
    assert runner._tree_digest(twin) == before


def test_evaluator_provenance_is_exact_checkout_and_package_version():
    provenance = runner.evaluator_provenance()
    assert len(provenance["evaluator_revision"]) == 40
    assert provenance["evaluator_version"]

def test_continuity_receipt_verifies_patch_result_and_independent_tree_postcheck():
    result = {
        "schema": "arena-result@1",
        "family": "reverse",
        "evaluator_revision": "a" * 40,
        "evaluator_version": "0.14.11",
        "patches": {"p.json": {"accepted": True}},
    }
    result_bytes = json.dumps(result, sort_keys=True).encode("utf-8")
    patch_bytes = b'{"schema":"arena-patch@1"}'
    postcheck = {
        "schema": "lab-postcheck@1",
        "status": "verified",
        "accepted": True,
        "family": "reverse",
        "evaluator_revision": "b" * 40,
        "evaluator_version": "0.14.11",
        "baseline_tree_sha256": "c" * 64,
        "candidate_tree_sha256": "d" * 64,
    }
    canonical = json.dumps(postcheck, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt = {
        "round_stamp": "S1",
        "outcome": "applied",
        "accepted": ["p.json"],
        "patch": "p.json",
        "patch_sha256": hashlib.sha256(patch_bytes).hexdigest(),
        "lab_result_sha256": hashlib.sha256(result_bytes).hexdigest(),
        "baseline_tree_sha256": "c" * 64,
        "resulting_tree_sha256": "d" * 64,
        "tree_digest_schema": "aether-tree-sha256@1",
        "evaluator_revision": "a" * 40,
        "evaluator_version": "0.14.11",
        "lab_postcheck": postcheck,
        "lab_postcheck_sha256": hashlib.sha256(canonical).hexdigest(),
    }
    verified = verify_receipt(receipt, ["p.json"], result, result_bytes, patch_bytes, "reverse", "S1")
    assert verified["ok"] is True
    receipt["patch_sha256"] = "0" * 64
    assert verify_receipt(receipt, ["p.json"], result, result_bytes, patch_bytes, "reverse", "S1")["ok"] is False


def test_continuity_receipt_verifies_no_accepted_patch_without_postcheck():
    result = {
        "schema": "arena-result@1",
        "family": "genesis",
        "evaluator_revision": "a" * 40,
        "evaluator_version": "0.14.11",
        "patches": {},
    }
    result_bytes = json.dumps(result, sort_keys=True).encode("utf-8")
    digest = "c" * 64
    receipt = {
        "round_stamp": "S2",
        "outcome": "none_accepted",
        "lab_result_sha256": hashlib.sha256(result_bytes).hexdigest(),
        "baseline_tree_sha256": digest,
        "resulting_tree_sha256": digest,
        "tree_digest_schema": "aether-tree-sha256@1",
        "evaluator_revision": "a" * 40,
        "evaluator_version": "0.14.11",
    }
    assert verify_receipt(receipt, [], result, result_bytes, None, "genesis", "S2")["ok"] is True
