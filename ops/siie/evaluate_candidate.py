"""Independent, non-executing structural validator for SIIE candidate snapshots."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import tomllib
from pathlib import Path, PurePosixPath
from typing import Any

EXPECTED = {
    "twin_genesis": "ecooorg/Aether_Genesis",
    "twin_revers": "ecooorg/Aether_Reverse",
}
ALLOWED_SUFFIXES = {
    ".py", ".json", ".toml", ".yaml", ".yml", ".md", ".txt",
    ".ts", ".js", ".mjs", ".sh", ".sql",
}
MAX_TREE_BYTES = 20 * 1024 * 1024


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_digest(rows: dict[str, str]) -> str:
    payload = json.dumps(sorted(rows.items()), separators=(",", ":")).encode("utf-8")
    return sha256(payload)


PROTECTED_NAMES = {"MANIFEST.json", "RECEIPT.json", "AGENTS.md", "CODEOWNERS", "SECURITY.md"}


def safe_relative(value: Any, *, allow_protected_baseline: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError("manifest_path_not_string")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or not path.parts
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise ValueError("unsafe_candidate_path")
    if not allow_protected_baseline and path.name in PROTECTED_NAMES:
        raise ValueError("protected_candidate_path")
    return path.as_posix()


def validate(candidate_root: Path, proposal_path: Path) -> dict[str, Any]:
    root = candidate_root.resolve(strict=True)
    if candidate_root.is_symlink() or not root.is_dir():
        raise ValueError("candidate_root_missing_or_symlink")
    manifest_path = root / "MANIFEST.json"
    receipt_path = root / "RECEIPT.json"
    if manifest_path.is_symlink() or receipt_path.is_symlink():
        raise ValueError("candidate_control_file_symlink")
    if proposal_path.is_symlink() or not proposal_path.is_file():
        raise ValueError("proposal_missing_or_symlink")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != "siie-candidate-snapshot@1":
        raise ValueError("candidate_manifest_schema_invalid")
    if proposal.get("schema") != "sei-tree-candidate@1":
        raise ValueError("proposal_schema_invalid")
    source_commit = manifest.get("source_commit")
    if not isinstance(source_commit, str) or len(source_commit) != 40 or any(
        char not in "0123456789abcdef" for char in source_commit
    ):
        raise ValueError("candidate_source_commit_invalid")
    twin = manifest.get("twin")
    if twin not in EXPECTED or manifest.get("repository") != EXPECTED[twin]:
        raise ValueError("candidate_repository_identity_invalid")
    target = "genesis" if twin == "twin_genesis" else "reverse"
    if manifest.get("target") != target or proposal.get("target") != target:
        raise ValueError("candidate_target_binding_invalid")
    if proposal.get("twin") != twin:
        raise ValueError("candidate_twin_binding_invalid")
    if manifest.get("executor") not in {"genesis", "reverse"} or proposal.get("executor") != manifest["executor"]:
        raise ValueError("candidate_executor_binding_invalid")
    for key in ("task_id", "package_id", "parent_tree_sha256", "candidate_tree_sha256"):
        if manifest.get(key) != proposal.get(key):
            raise ValueError("candidate_proposal_binding_mismatch:" + key)
    if manifest.get("candidate_executed") is not False or manifest.get("live_source_modified") is not False:
        raise ValueError("candidate_execution_or_live_write_flag_invalid")
    if receipt.get("status") != "candidate_snapshot_prepared" or receipt.get("candidate_executed") is not False:
        raise ValueError("candidate_preparation_receipt_invalid")
    parent_raw = manifest.get("parent_files")
    if not isinstance(parent_raw, dict) or not parent_raw:
        raise ValueError("candidate_parent_file_inventory_missing")
    parent_files: dict[str, str] = {}
    for raw_name, raw_digest in parent_raw.items():
        name = safe_relative(raw_name, allow_protected_baseline=True)
        if not isinstance(raw_digest, str) or len(raw_digest) != 64:
            raise ValueError("candidate_parent_file_digest_invalid:" + name)
        parent_files[name] = raw_digest
    if tree_digest(parent_files) != manifest.get("parent_tree_sha256"):
        raise ValueError("candidate_parent_tree_digest_mismatch")

    changes = proposal.get("changes")
    if not isinstance(changes, list) or not changes:
        raise ValueError("proposal_change_inventory_missing")
    change_map: dict[str, dict[str, Any]] = {}
    for change in changes:
        if not isinstance(change, dict):
            raise ValueError("proposal_change_row_invalid")
        name = safe_relative(change.get("path"))
        if name in change_map:
            raise ValueError("proposal_duplicate_change_path")
        operation = change.get("operation")
        parent_sha = change.get("parent_sha256")
        if operation == "create":
            if name in parent_files or parent_sha is not None:
                raise ValueError("proposal_create_parent_mismatch:" + name)
        elif operation in {"update", "delete"}:
            if parent_files.get(name) != parent_sha:
                raise ValueError("proposal_parent_sha_mismatch:" + name)
        else:
            raise ValueError("proposal_operation_invalid:" + name)
        change_map[name] = change

    rows = manifest.get("files")
    if not isinstance(rows, list) or not rows:
        raise ValueError("candidate_file_inventory_missing")
    hashes: dict[str, str] = {}
    total = 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("candidate_manifest_row_invalid")
        name = safe_relative(row.get("path"), allow_protected_baseline=True)
        if name in hashes:
            raise ValueError("candidate_duplicate_path")
        path = root.joinpath(*PurePosixPath(name).parts)
        current = root
        for part in PurePosixPath(name).parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("candidate_symlink_forbidden:" + name)
        if not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError("candidate_file_missing_or_outside_root:" + name)
        data = path.read_bytes()
        digest = sha256(data)
        if len(data) != row.get("bytes") or digest != row.get("sha256"):
            raise ValueError("candidate_file_digest_mismatch:" + name)
        text = data.decode("utf-8")
        suffix = path.suffix.lower()
        if suffix == ".py":
            ast.parse(text, filename=name)
        elif suffix == ".json":
            json.loads(text)
        elif suffix == ".toml":
            tomllib.loads(text)
        change = change_map.get(name)
        if change is None:
            if parent_files.get(name) != digest:
                raise ValueError("candidate_unproposed_file_change:" + name)
        elif change.get("operation") == "delete":
            raise ValueError("deleted_candidate_file_present:" + name)
        elif change.get("candidate_sha256") != digest:
            raise ValueError("proposal_candidate_sha_mismatch:" + name)
        if name in PROTECTED_NAMES and parent_files.get(name) != digest:
            raise ValueError("protected_baseline_file_changed:" + name)
        hashes[name] = digest
        total += len(data)

    for name, parent_sha in parent_files.items():
        change = change_map.get(name)
        if name not in hashes:
            if change is None or change.get("operation") != "delete":
                raise ValueError("candidate_parent_file_missing_without_delete:" + name)
        elif change is not None and change.get("operation") == "delete":
            raise ValueError("deleted_candidate_file_present:" + name)
    for name, change in change_map.items():
        if change.get("operation") == "delete":
            if name in hashes:
                raise ValueError("deleted_candidate_file_present:" + name)
        elif name not in hashes:
            raise ValueError("proposal_candidate_file_missing:" + name)

    all_paths = list(root.rglob("*"))
    if any(path.is_symlink() for path in all_paths):
        raise ValueError("candidate_tree_contains_symlink")
    actual = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and path.relative_to(root).as_posix() not in {"MANIFEST.json", "RECEIPT.json"}
    }
    if actual != set(hashes):
        raise ValueError("candidate_inventory_does_not_match_tree")
    if total != manifest.get("total_bytes") or total > MAX_TREE_BYTES:
        raise ValueError("candidate_total_size_invalid")
    digest = tree_digest(hashes)
    if digest != manifest.get("candidate_tree_sha256"):
        raise ValueError("candidate_tree_digest_mismatch")
    return {
        "schema": "lab-siie-independent-verdict@1",
        "status": "VALIDATED_FOR_SANDBOX",
        "executor": manifest["executor"],
        "target": target,
        "twin": twin,
        "repository": manifest["repository"],
        "source_commit": manifest.get("source_commit"),
        "package_id": manifest["package_id"],
        "task_id": manifest["task_id"],
        "parent_tree_sha256": manifest["parent_tree_sha256"],
        "candidate_tree_sha256": digest,
        "files_checked": len(hashes),
        "bytes_checked": total,
        "static_checks": [
            "manifest_binding", "path_safety", "file_inventory", "sha256",
            "python_ast", "json", "toml",
        ],
        "candidate_executed": False,
        "behavioral_improvement_claimed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--proposal", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        verdict = validate(args.candidate, args.proposal)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError, SyntaxError) as error:
        verdict = {
            "schema": "lab-siie-independent-verdict@1",
            "status": "REJECTED",
            "reason": str(error),
            "candidate_executed": False,
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(verdict, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(verdict, sort_keys=True))
    return 0 if verdict["status"] == "VALIDATED_FOR_SANDBOX" else 1


if __name__ == "__main__":
    raise SystemExit(main())
