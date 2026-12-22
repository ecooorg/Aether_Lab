#!/usr/bin/env python3
"""Read-only continuity monitor for the two cross-arena directions.

GREEN requires fresh successful author/Lab/apply workflows and a matching Lab
round -> twin APPLIED.json receipt. Missing evidence is UNKNOWN/RED, never GREEN.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = "ecooorg"
API = "https://api.github.com"
NOW = dt.datetime.now(dt.UTC)
LIMITS = {
    "author_minutes": 90,
    "lab_minutes": 420,
    "apply_minutes": 180,
}
DIRECTIONS = {
    "genesis_to_reverse": {
        "author_repo": "Aether_Genesis",
        "author_workflow": "arena-patch.yml",
        "family": "reverse",
        "target_repo": "Aether_Reverse",
        "apply_workflow": "twin-apply.yml",
    },
    "reverse_to_genesis": {
        "author_repo": "Aether_Reverse",
        "author_workflow": "aether_arena_patch.yml",
        "family": "genesis",
        "target_repo": "Aether_Genesis",
        "apply_workflow": "twin-apply.yml",
    },
}


def gh(path: str, token: str) -> dict | list:
    env = dict(os.environ, GH_TOKEN=token)
    done = subprocess.run(
        ["gh", "api", path],
        capture_output=True, text=True, timeout=45, check=False, env=env,
    )
    if done.returncode:
        raise RuntimeError(done.stderr.strip()[:300] or f"GitHub API failed: {path}")
    return json.loads(done.stdout)


def age_minutes(value: str | None) -> float | None:
    if not value:
        return None
    stamp = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return max(0.0, (NOW - stamp).total_seconds() / 60.0)


def workflow(repo: str, filename: str, token: str, max_age: int, required_artifact: str | None = None) -> dict:
    path = f"repos/{ROOT}/{repo}/actions/workflows/{filename}/runs?per_page=10"
    data = gh(path, token)
    rows = data.get("workflow_runs", [])
    if not rows:
        return {"ok": False, "state": "no_runs", "age_minutes": None}
    # Ignore a currently running newest attempt and inspect the latest completed attempt.
    run = next((item for item in rows if item.get("status") == "completed"), rows[0])
    age = age_minutes(run.get("updated_at") or run.get("created_at"))
    ok = (
        run.get("status") == "completed"
        and run.get("conclusion") == "success"
        and age is not None
        and age <= max_age
    )
    artifact_ok = True
    if required_artifact and run.get("status") == "completed":
        artifacts = gh(f"repos/{ROOT}/{repo}/actions/runs/{run['id']}/artifacts", token)
        artifact_ok = any(
            item.get("name") == required_artifact and not item.get("expired")
            for item in artifacts.get("artifacts", [])
        )
    return {
        "ok": ok and artifact_ok,
        "state": run.get("conclusion") if run.get("status") == "completed" else run.get("status"),
        "age_minutes": round(age, 1) if age is not None else None,
        "run_id": run.get("id"),
        "artifact_ok": artifact_ok,
        "html_url": run.get("html_url"),
    }


def content(repo: str, path: str, token: str) -> str:
    row = gh(f"repos/{ROOT}/{repo}/contents/{path}?ref=main", token)
    if isinstance(row, list):
        raise RuntimeError(f"expected file: {path}")
    if row.get("encoding") != "base64":
        raise RuntimeError(f"unexpected encoding for {path}")
    return base64.b64decode(row["content"]).decode("utf-8")


def latest_round(family: str, token: str) -> tuple[str, dict, float | None]:
    rows = gh(f"repos/{ROOT}/Aether-data/contents/arena/results?ref=main", token)
    names = sorted(
        row["name"] for row in rows
        if row.get("type") == "file"
        and row["name"].startswith(f"round-{family}-")
        and row["name"].endswith(".json")
    )
    if not names:
        raise RuntimeError(f"no round result for {family}")
    name = names[-1]
    commits = gh(
        f"repos/{ROOT}/Aether-data/commits?path=arena/results/{name}&per_page=1", token
    )
    age = age_minutes(commits[0]["commit"]["committer"]["date"]) if commits else None
    return name, json.loads(content("Aether-data", f"arena/results/{name}", token)), age


def applied_state(repo: str, token: str) -> dict:
    return json.loads(content(repo, "arena_target/APPLIED.json", token))


def verify_receipt(
    receipt: dict | None,
    accepted: list[str],
    result: dict,
    result_bytes: bytes,
    patch_bytes: bytes | None = None,
    family: str | None = None,
    expected_stamp: str | None = None,
) -> dict:
    """Verify a receiver receipt against exact private Lab result/patch bytes and Lab post-check."""
    if not isinstance(receipt, dict):
        return {"ok": False, "state": "missing_receipt", "digest_checks": {}}
    result_digest = hashlib.sha256(result_bytes).hexdigest()
    checks = {
        "result_digest": receipt.get("lab_result_sha256") == result_digest,
        "result_identity": result.get("schema") == "arena-result@1" and result.get("family") == family,
        "round_stamp": receipt.get("round_stamp") == expected_stamp,
        "result_evaluator": (
            receipt.get("evaluator_revision") == result.get("evaluator_revision")
            and receipt.get("evaluator_version") == result.get("evaluator_version")
            and isinstance(result.get("evaluator_revision"), str)
            and len(result.get("evaluator_revision", "")) == 40
            and bool(result.get("evaluator_version"))
        ),
    }
    if not accepted:
        checks["none_accepted"] = receipt.get("outcome") == "none_accepted" and not receipt.get("accepted")
        checks["unchanged_tree"] = (
            receipt.get("tree_digest_schema") == "aether-tree-sha256@1"
            and receipt.get("baseline_tree_sha256") == receipt.get("resulting_tree_sha256")
            and isinstance(receipt.get("baseline_tree_sha256"), str)
            and len(receipt.get("baseline_tree_sha256", "")) == 64
        )
        ok = all(checks.values())
        return {
            "ok": ok,
            "state": receipt.get("outcome"),
            "round": receipt.get("round_stamp"),
            "digest_checks": checks,
        }

    patch_name = receipt.get("patch")
    checks["accepted_patch"] = receipt.get("outcome") == "applied" and patch_name in accepted
    checks["accepted_set"] = set(receipt.get("accepted") or []) == set(accepted)
    checks["patch_digest"] = (
        patch_bytes is not None
        and receipt.get("patch_sha256") == hashlib.sha256(patch_bytes).hexdigest()
    )
    postcheck = receipt.get("lab_postcheck")
    if not isinstance(postcheck, dict):
        postcheck = {}
    canonical_postcheck = json.dumps(postcheck, sort_keys=True, separators=(",", ":")).encode("utf-8")
    checks["postcheck_digest"] = (
        receipt.get("lab_postcheck_sha256") == hashlib.sha256(canonical_postcheck).hexdigest()
    )
    checks["postcheck_acceptance"] = (
        postcheck.get("schema") == "lab-postcheck@1"
        and postcheck.get("status") == "verified"
        and postcheck.get("accepted") is True
        and postcheck.get("family") == family
        and isinstance(postcheck.get("evaluator_revision"), str)
        and len(postcheck.get("evaluator_revision", "")) == 40
        and bool(postcheck.get("evaluator_version"))
    )
    checks["tree_binding"] = (
        receipt.get("tree_digest_schema") == "aether-tree-sha256@1"
        and isinstance(receipt.get("baseline_tree_sha256"), str)
        and len(receipt.get("baseline_tree_sha256", "")) == 64
        and isinstance(receipt.get("resulting_tree_sha256"), str)
        and len(receipt.get("resulting_tree_sha256", "")) == 64
        and postcheck.get("baseline_tree_sha256") == receipt.get("baseline_tree_sha256")
        and postcheck.get("candidate_tree_sha256") == receipt.get("resulting_tree_sha256")
    )
    ok = all(checks.values())
    return {
        "ok": ok,
        "state": receipt.get("outcome"),
        "patch": patch_name,
        "round": receipt.get("round_stamp"),
        "digest_checks": checks,
    }


def direction_status(key: str, cfg: dict, read_token: str, data_token: str, lab_status: dict) -> dict:
    author = workflow(
        cfg["author_repo"], cfg["author_workflow"], read_token,
        LIMITS["author_minutes"], required_artifact="arena-patch-report"
    )
    apply = workflow(cfg["target_repo"], cfg["apply_workflow"], read_token, LIMITS["apply_minutes"])
    result_name, result, result_age = latest_round(cfg["family"], data_token)
    stamp = result_name.removeprefix(f"round-{cfg['family']}-").removesuffix(".json")
    patches = result.get("patches") or {}
    accepted = sorted(name for name, verdict in patches.items() if verdict.get("accepted") is True)
    state = applied_state(cfg["target_repo"], read_token)
    receipt = (state.get("rounds") or {}).get(stamp)
    result_bytes = content("Aether-data", f"arena/results/{result_name}", data_token).encode("utf-8")
    patch_bytes = None
    if accepted and receipt and receipt.get("patch") in accepted:
        try:
            patch_bytes = content(
                "Aether-data", f"arena/patches/{stamp}/{receipt['patch']}", data_token
            ).encode("utf-8")
        except (OSError, RuntimeError, KeyError):
            patch_bytes = None
    application = verify_receipt(
        receipt, accepted, result, result_bytes, patch_bytes, cfg["family"], stamp
    )
    round_fresh = result_age is not None and result_age <= LIMITS["lab_minutes"]
    round_check = {
        "ok": round_fresh,
        "state": "fresh" if round_fresh else "stale_or_unknown",
        "age_minutes": round(result_age, 1) if result_age is not None else None,
    }
    checks = {
        "author": author,
        "lab": lab_status,
        "lab_round_freshness": round_check,
        "apply": apply,
        "round_receipt": application,
    }
    green = all(row.get("ok") for row in checks.values())
    return {
        "status": "GREEN" if green else "RED",
        "direction": key,
        "target_twin": f"{cfg['target_repo']}/arena_target",
        "latest_lab_round": result_name,
        "accepted_patch_count": len(accepted),
        "checks": checks,
    }



def persist_qualification(report: dict, token: str) -> dict:
    """Persist the 72-hour GREEN streak in Aether-data; every check is auditable in Git history."""
    import tempfile

    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp) / "data"
        url = f"https://x-access-token:{token}@github.com/ecooorg/Aether-data.git"
        clone = subprocess.run(
            ["git", "clone", "--quiet", "--depth", "1", url, str(repo)],
            capture_output=True, text=True, timeout=90, check=False,
        )
        if clone.returncode:
            raise RuntimeError("cannot read continuity state from Aether-data")
        state_path = repo / "arena" / "continuity" / "state.json"
        state_path.parent.mkdir(parents=True, exist_ok=True)
        if state_path.exists():
            previous = json.loads(state_path.read_text(encoding="utf-8"))
        else:
            previous = {"schema": "aether-continuity-state@1", "resets": 0}
        now = NOW
        previous_check = previous.get("last_checked_at")
        gap = None
        if previous_check:
            gap = (now - dt.datetime.fromisoformat(previous_check)).total_seconds()
        continuous = (
            report.get("status") == "GREEN"
            and previous.get("status") == "GREEN"
            and gap is not None
            and 0 <= gap <= 600
            and previous.get("green_since")
        )
        if report.get("status") == "GREEN":
            green_since = previous["green_since"] if continuous else now.isoformat()
            checks = int(previous.get("green_checks", 0)) + 1 if continuous else 1
            seconds = max(0.0, (now - dt.datetime.fromisoformat(green_since)).total_seconds())
        else:
            green_since = None
            checks = 0
            seconds = 0.0
        resets = int(previous.get("resets", 0))
        if previous.get("green_since") and not continuous:
            resets += 1
        qualification = {
            "schema": "aether-continuity-state@1",
            "status": report.get("status", "UNKNOWN"),
            "last_checked_at": now.isoformat(),
            "green_since": green_since,
            "green_checks": checks,
            "continuous_seconds": int(seconds),
            "required_seconds": 72 * 60 * 60,
            "qualified_72h": bool(report.get("status") == "GREEN" and seconds >= 72 * 60 * 60),
            "resets": resets,
            "last_monitor_run": os.environ.get("GITHUB_RUN_ID"),
        }
        state_path.write_text(json.dumps(qualification, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=repo, check=True)
        subprocess.run(
            ["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
            cwd=repo, check=True,
        )
        subprocess.run(["git", "add", "arena/continuity/state.json"], cwd=repo, check=True)
        subprocess.run(
            ["git", "commit", "-m", "continuity: record five-minute proof checkpoint [skip ci]"],
            cwd=repo, capture_output=True, text=True, check=True,
        )
        pushed = False
        for _ in range(3):
            result = subprocess.run(
                ["git", "push", "origin", "HEAD:main"],
                cwd=repo, capture_output=True, text=True, check=False, timeout=90,
            )
            if result.returncode == 0:
                pushed = True
                break
            subprocess.run(["git", "pull", "--rebase", "origin", "main"], cwd=repo,
                           capture_output=True, text=True, check=False, timeout=90)
        if not pushed:
            raise RuntimeError("cannot persist continuity checkpoint to Aether-data")
        return qualification


def main() -> int:
    read_token = os.environ.get("ECOOORG_READ_TOKEN", "")
    data_token = os.environ.get("ECOOORG_DATA_TOKEN", "")
    if not read_token or not data_token:
        print(json.dumps({"status": "UNKNOWN", "reason": "required read/data token is missing"}))
        return 1
    try:
        lab = workflow("Aether_Lab", "arena.yml", read_token, LIMITS["lab_minutes"])
        directions = [
            direction_status(key, cfg, read_token, data_token, lab)
            for key, cfg in DIRECTIONS.items()
        ]
        overall = "GREEN" if all(row["status"] == "GREEN" for row in directions) else "RED"
        report = {
            "schema": "aether-continuity@1",
            "checked_at": NOW.isoformat(),
            "status": overall,
            "limits_minutes": LIMITS,
            "lab_workflow": lab,
            "directions": directions,
            "meaning": (
                "GREEN means fresh successful workflows plus a matching Lab verdict "
                "and twin application receipt in both directions."
            ),
        }
    except Exception as error:  # missing evidence/API access is never GREEN
        report = {
            "schema": "aether-continuity@1",
            "checked_at": NOW.isoformat(),
            "status": "UNKNOWN",
            "error": str(error),
            "limits_minutes": LIMITS,
        }
    try:
        report["qualification"] = persist_qualification(report, data_token)
    except Exception as error:
        report["status"] = "UNKNOWN"
        report["qualification_persistence_error"] = str(error)
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    Path("continuity-report.json").write_text(text, encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("# Aether cross-arena continuity\n\n")
            stream.write(f"**Status: {report['status']}** — checked {report['checked_at']}\n\n")
            for row in report.get("directions", []):
                stream.write(f"## {row['direction']}: {row['status']}\n\n")
                stream.write(f"- Target: {row['target_twin']}\n")
                stream.write(f"- Latest Lab round: {row['latest_lab_round']}\n")
                stream.write(f"- Accepted patches: {row['accepted_patch_count']}\n")
                for name, check in row["checks"].items():
                    state = check["state"] if "state" in check else ("OK" if check.get("ok") else "FAIL")
                    stream.write(f"- {name}: {state}\n")
                stream.write("\n")
            if report.get("error"):
                stream.write(f"Monitor error: {report['error']}\n")
    print(text)
    return 0 if report["status"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
