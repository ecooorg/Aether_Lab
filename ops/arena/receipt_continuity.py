"""Read-only verifier for cross-agent Arena receipt continuity."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(
        char in "0123456789abcdef" for char in value
    )


def _is_git_sha(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 40 and value == value.lower() and all(
        char in "0123456789abcdef" for char in value
    )


def _safe_file(root: Path, relative: str) -> Path:
    path = PurePosixPath(relative)
    if path.is_absolute() or not path.parts or ".." in path.parts:
        raise ValueError("unsafe_relative_path:" + relative)
    candidate = root.joinpath(*path.parts)
    current = root
    for part in path.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("symlink_in_evidence_path:" + relative)
    if not candidate.is_file() or not candidate.resolve().is_relative_to(root.resolve()):
        raise ValueError("evidence_file_missing_or_outside_root:" + relative)
    return candidate


def tree_digest(root: Path) -> str:
    """Match the canonical receiver/Lab digest; APPLIED.json is intentionally excluded."""
    digest = hashlib.sha256()
    for item in sorted(root.rglob("*")):
        relative_path = item.relative_to(root)
        relative = relative_path.as_posix()
        if item.is_symlink():
            raise ValueError("symlink_in_target_tree:" + relative)
        if any(part in {".git", "__pycache__"} for part in relative_path.parts):
            continue
        if relative == "APPLIED.json":
            continue
        if item.is_file():
            digest.update(relative.encode("utf-8") + b"\\0")
            digest.update(item.read_bytes())
            digest.update(b"\\0")
    return digest.hexdigest()


def verify_manifest(root: Path, family: str) -> int:
    manifest_path = _safe_file(root, "MANIFEST.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_repo = "ecooorg/Aether_Reverse" if family == "reverse" else "ecooorg/Aether_Genesis"
    if not isinstance(manifest, dict) or manifest.get("schema") != "arena-twin-manifest@1":
        raise ValueError("target_manifest_schema_invalid")
    if manifest.get("repository") != expected_repo or not _is_git_sha(manifest.get("source_commit")):
        raise ValueError("target_manifest_source_binding_invalid")
    rows = manifest.get("files")
    if not isinstance(rows, list) or not rows:
        raise ValueError("target_manifest_files_missing")
    total = 0
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            raise ValueError("target_manifest_row_invalid")
        relative = row["path"]
        if relative in seen:
            raise ValueError("target_manifest_duplicate_path:" + relative)
        seen.add(relative)
        content = _safe_file(root, relative).read_bytes()
        if len(content) != row.get("bytes") or _sha256(content) != row.get("sha256"):
            raise ValueError("target_manifest_file_digest_mismatch:" + relative)
        total += len(content)
    if total != manifest.get("total_bytes"):
        raise ValueError("target_manifest_total_bytes_mismatch")
    actual = {
        item.relative_to(root).as_posix()
        for item in root.rglob("*")
        if item.is_file()
        and item.relative_to(root).as_posix() not in {"MANIFEST.json", "APPLIED.json", "README.md"}
        and not any(part in {".git", "__pycache__"} for part in item.relative_to(root).parts)
    }
    if actual != seen:
        raise ValueError("target_manifest_file_set_mismatch")
    return total


def _read_result(data: Path, family: str, stamp: str, entry: dict[str, Any]) -> dict[str, Any]:
    relative = f"arena/results/round-{family}-{stamp}.json"
    result_bytes = _safe_file(data, relative).read_bytes()
    if _sha256(result_bytes) != entry.get("lab_result_sha256"):
        raise ValueError(f"{family}:{stamp}:lab_result_sha256_mismatch")
    result = json.loads(result_bytes)
    if not isinstance(result, dict) or result.get("schema") != "arena-result@1":
        raise ValueError(f"{family}:{stamp}:lab_result_schema_invalid")
    if result.get("family") != family:
        raise ValueError(f"{family}:{stamp}:lab_result_family_mismatch")
    return result


def _verify_applied(
    family: str, stamp: str, entry: dict[str, Any], result: dict[str, Any], data: Path
) -> None:
    revision = entry.get("evaluator_revision")
    version = entry.get("evaluator_version")
    if not _is_git_sha(revision) or not isinstance(version, str) or not version:
        raise ValueError(f"{family}:{stamp}:applied_receipt_missing_evaluator_provenance")
    if result.get("evaluator_revision") != revision or result.get("evaluator_version") != version:
        raise ValueError(f"{family}:{stamp}:lab_result_evaluator_provenance_mismatch")

    patch_name = entry.get("patch")
    if not isinstance(patch_name, str) or PurePosixPath(patch_name).name != patch_name:
        raise ValueError(f"{family}:{stamp}:applied_patch_name_unsafe")
    patch_bytes = _safe_file(data, f"arena/patches/{stamp}/{patch_name}").read_bytes()
    if _sha256(patch_bytes) != entry.get("patch_sha256"):
        raise ValueError(f"{family}:{stamp}:patch_sha256_mismatch")
    patch = json.loads(patch_bytes)
    if not isinstance(patch, dict) or patch.get("schema") != "arena-patch@1":
        raise ValueError(f"{family}:{stamp}:patch_schema_invalid")
    if patch.get("twin") != f"aether_{family}":
        raise ValueError(f"{family}:{stamp}:patch_twin_mismatch")

    patches = result.get("patches")
    if not isinstance(patches, dict):
        raise ValueError(f"{family}:{stamp}:lab_result_patch_map_invalid")
    verdict = patches.get(patch_name)
    if not isinstance(verdict, dict) or verdict.get("accepted") is not True:
        raise ValueError(f"{family}:{stamp}:lab_result_does_not_accept_applied_patch")
    if patch_name not in entry.get("accepted", []):
        raise ValueError(f"{family}:{stamp}:applied_patch_absent_from_receipt_acceptance")

    report = entry.get("lab_postcheck")
    if not isinstance(report, dict):
        raise ValueError(f"{family}:{stamp}:independent_postcheck_missing")
    if (
        report.get("schema") != "lab-postcheck@1"
        or report.get("accepted") is not True
        or report.get("family") != family
        or not _is_git_sha(report.get("evaluator_revision"))
        or not isinstance(report.get("evaluator_version"), str)
        or not report.get("evaluator_version")
    ):
        raise ValueError(f"{family}:{stamp}:independent_postcheck_invalid")
    if report.get("baseline_tree_sha256") != entry.get("baseline_tree_sha256"):
        raise ValueError(f"{family}:{stamp}:postcheck_baseline_digest_mismatch")
    if report.get("candidate_tree_sha256") != entry.get("resulting_tree_sha256"):
        raise ValueError(f"{family}:{stamp}:postcheck_candidate_digest_mismatch")
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if _sha256(canonical) != entry.get("lab_postcheck_sha256"):
        raise ValueError(f"{family}:{stamp}:postcheck_sha256_mismatch")


def verify_receiver(family: str, target: Path, data: Path) -> dict[str, Any]:
    if family not in {"reverse", "genesis"}:
        raise ValueError("unknown_receiver_family")
    if target.is_symlink() or data.is_symlink():
        raise ValueError(f"{family}:receiver_or_data_root_is_symlink")
    target, data = target.resolve(), data.resolve()
    if not target.is_dir() or not data.is_dir():
        raise ValueError(f"{family}:target_or_private_data_directory_missing")
    manifest_bytes = verify_manifest(target, family)
    current_digest = tree_digest(target)
    state_path = _safe_file(target, "APPLIED.json")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("schema") != "twin-applied@1":
        raise ValueError(f"{family}:APPLIED_json_schema_invalid")
    rounds = state.get("rounds")
    if not isinstance(rounds, dict):
        raise ValueError(f"{family}:APPLIED_json_rounds_invalid")

    previous_result: str | None = None
    verified_rounds = 0
    applied_rounds = 0
    legacy_noop_rounds = 0
    warnings: list[str] = []
    for stamp, raw_entry in sorted(rounds.items()):
        if not isinstance(raw_entry, dict):
            raise ValueError(f"{family}:{stamp}:receipt_entry_invalid")
        entry = raw_entry
        outcome = entry.get("outcome")
        accepted = entry.get("accepted", [])
        if not isinstance(accepted, list):
            raise ValueError(f"{family}:{stamp}:accepted_list_invalid")
        digest_fields = (
            "lab_result_sha256",
            "baseline_tree_sha256",
            "resulting_tree_sha256",
            "tree_digest_schema",
        )
        if not any(field in entry for field in digest_fields):
            if outcome in {"none_accepted", "missing_evaluator_provenance", "skipped"} and not accepted:
                legacy_noop_rounds += 1
                warnings.append(f"{stamp}:legacy_non_applied_receipt_without_digests")
                continue
            raise ValueError(f"{family}:{stamp}:unverifiable_receipt_could_hide_mutation")

        if (
            not _is_sha256(entry.get("lab_result_sha256"))
            or not _is_sha256(entry.get("baseline_tree_sha256"))
            or not _is_sha256(entry.get("resulting_tree_sha256"))
            or entry.get("tree_digest_schema") != "aether-tree-sha256@1"
        ):
            raise ValueError(f"{family}:{stamp}:receipt_digest_fields_invalid")
        if previous_result is not None and entry["baseline_tree_sha256"] != previous_result:
            raise ValueError(f"{family}:{stamp}:receipt_tree_chain_discontinuity")
        result = _read_result(data, family, stamp, entry)
        revision = entry.get("evaluator_revision")
        version = entry.get("evaluator_version")
        if revision is not None and result.get("evaluator_revision") != revision:
            raise ValueError(f"{family}:{stamp}:result_evaluator_revision_mismatch")
        if version is not None and result.get("evaluator_version") != version:
            raise ValueError(f"{family}:{stamp}:result_evaluator_version_mismatch")

        if outcome == "applied":
            _verify_applied(family, stamp, entry, result, data)
            applied_rounds += 1
        elif outcome in {"none_accepted", "missing_evaluator_provenance", "skipped"}:
            if entry["resulting_tree_sha256"] != entry["baseline_tree_sha256"]:
                raise ValueError(f"{family}:{stamp}:non_applied_round_changed_target_tree")
            if outcome == "none_accepted" and accepted:
                raise ValueError(f"{family}:{stamp}:none_accepted_receipt_lists_accepted_patches")
            if outcome == "missing_evaluator_provenance":
                warnings.append(f"{stamp}:receiver_failed_closed_on_missing_evaluator_provenance")
        else:
            raise ValueError(f"{family}:{stamp}:unknown_receipt_outcome")
        previous_result = entry["resulting_tree_sha256"]
        verified_rounds += 1

    if previous_result is not None and current_digest != previous_result:
        raise ValueError(f"{family}:current_tree_does_not_match_latest_receipt")
    return {
        "family": family,
        "status": "green",
        "rounds": len(rounds),
        "verified_rounds": verified_rounds,
        "applied_rounds": applied_rounds,
        "legacy_noop_rounds": legacy_noop_rounds,
        "warnings": warnings,
        "manifest_bytes": manifest_bytes,
        "current_tree_sha256": current_digest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--reverse", type=Path, required=True)
    parser.add_argument("--genesis", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("arena-continuity.json"))
    args = parser.parse_args(argv)
    receivers = {}
    errors = []
    for family, target in (("reverse", args.reverse), ("genesis", args.genesis)):
        try:
            receivers[family] = verify_receiver(family, target, args.data)
        except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
            errors.append({"family": family, "reason": str(error)})
    overall_status = "red" if errors else "green"
    report = {
        "schema": "arena-receipt-continuity@1",
        "status": overall_status,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "receivers": receivers,
        "errors": errors,
    }
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
