"""Permanent data archive in Aether_Lab main (owner decision 2026-12-19).

Every piece of project data must live permanently in GitHub main (or, if sensitive, in the private
ecooorg/Aether-data): never only in workflow artifacts (deleted after 90 days), working branches or clouds.
This script copies, incrementally and idempotently:

* workflow artifacts of Aether_Reverse, Aether_Genesis and Aether_Lab into ``data/artifacts/``: files are stored
  once by content (``objects/<sha[:2]>/<sha>``) and each artifact gets a manifest
  ``<repo>/<workflow>/<run_id>/<artifact>.json`` (name, run, created_at, size, file path -> sha256), so thousands of
  near-identical artifacts do not multiply the checkout;
* non-main branches of the three repositories into ``data/branches/<repo>/<branch>/``: data branches as a file
  snapshot, code branches (listed in CODE_BRANCHES) as a patch series against main plus their head sha.

Usage: python ops/data-archive/archive_data.py --root . [--max-artifacts N]
Needs GH_TOKEN with Actions read on the three repositories (secret ECOOORG_READ_TOKEN).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from slices import (
    SKIP_ARTIFACTS,
    SLICE_ARTIFACTS,
    SLICE_FILES,
    artifact_family,
    collapse,
    dropped,
    slice_dir,
    write_slice,
)

REPOS = ("Aether_Reverse", "Aether_Genesis", "Aether_Lab")
OWNER = "ecooorg"
# Core C2: automated disposable branches (a candidate under test, a rollback drill) are deleted by the run that made
# them and hold nothing unique; they are never copied.
# Bot branches (dependabot) hold only an upstream bump and live on GitHub until merged or closed: a file snapshot of one
# copied the whole repository, nested data/ included (227 MB on 2026-12-20).
DISPOSABLE = ("aether-test-evolution/", "aether-drill/", "dependabot/")
# Former data branches are copied under their own folders of main (data/logs, data/ace-ledger, ...): never again here.
COPIED_ELSEWHERE = {"workflow-logs", "ace-ledger", "lab-ledger", "archive"}
CODE_BRANCHES = {"aether-evolution-lineage", "feat/harder-tasks", "fix/health-check-lab-ci"}
MAX_FILE_BYTES = 90 * 1024 * 1024  # GitHub refuses files over 100 MB; larger ones are recorded by hash only


def api(path: str, token: str) -> dict:
    request = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def download(url: str, token: str) -> bytes:
    """Artifact zip through gh, which drops the token on the redirect to blob storage (urllib keeps it, and the
    storage host then refuses or stalls)."""
    path = url.split("https://api.github.com", 1)[1]
    done = subprocess.run(
        ["gh", "api", path], capture_output=True, timeout=180, check=True, env={**os.environ, "GH_TOKEN": token}
    )
    return done.stdout


def store(objects: Path, data: bytes) -> str:
    digest = hashlib.sha256(data).hexdigest()
    path = objects / digest[:2] / digest
    if not path.exists() and not path.with_name(f"{digest}.delta").exists() and len(data) <= MAX_FILE_BYTES:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return digest


def safe(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)[:120] or "_"


def list_artifacts(repo: str, token: str) -> list:
    out, page = [], 1
    while True:
        batch = api(f"/repos/{OWNER}/{repo}/actions/artifacts?per_page=100&page={page}", token)["artifacts"]
        if not batch:
            return out
        out.extend(a for a in batch if not a["expired"])
        page += 1


def archive_artifacts(root: Path, token: str, limit: int) -> dict:
    """Copy new artifacts. Size policy (Owner decision 2026-12-19, repository budget 100 MB): log artifacts are skipped
    (the logs are under data/logs); cumulative files (SLICE_FILES) are kept as one xz slice per day, taken from the
    newest artifact of a finished UTC day; everything else is stored once by content as before."""
    base = root / "data" / "artifacts"
    objects = base / "objects"
    index_path = base / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {"done": {}}
    done = {repo: set(ids) for repo, ids in index["done"].items()}
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    copied = 0
    for repo in REPOS:
        seen = done.setdefault(repo, set())
        artifacts = list_artifacts(repo, token)
        newest: dict = {}
        for artifact in artifacts:
            family = artifact_family(artifact["name"])
            key = (family, artifact["created_at"][:10])
            if family in SLICE_ARTIFACTS and (key not in newest or artifact["created_at"] > newest[key]["created_at"]):
                newest[key] = artifact
        for artifact in artifacts:
            if copied >= limit:
                break
            if str(artifact["id"]) in seen:
                continue
            family = artifact_family(artifact["name"])
            day = artifact["created_at"][:10]
            if family.startswith(SKIP_ARTIFACTS):
                seen.add(str(artifact["id"]))
                continue
            sliced = family in SLICE_ARTIFACTS
            if sliced:
                if day >= today:
                    continue  # the day is not finished: its slice comes from the last artifact of the day
                if newest[(family, day)]["id"] != artifact["id"]:
                    seen.add(str(artifact["id"]))
                    continue
            run = artifact.get("workflow_run") or {}
            try:
                blob = download(artifact["archive_download_url"], token)
                files = {}
                with zipfile.ZipFile(io.BytesIO(blob)) as archive:
                    for member in archive.infolist():
                        if member.is_dir():
                            continue
                        data = archive.read(member)
                        entry = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
                        if sliced and member.filename in SLICE_FILES:
                            path = write_slice(slice_dir(root, repo, family, member.filename), day, data)
                            entry.update(stored=False, slice=path.relative_to(root).as_posix())
                        elif reason := dropped(family, member.filename, len(data)):
                            entry.update(stored=False, note=reason)
                        else:
                            entry["sha256"] = store(objects, data)
                            entry["stored"] = len(data) <= MAX_FILE_BYTES
                        files[member.filename] = entry
            except Exception as exc:  # noqa: BLE001 - recorded, retried next run
                print(f"skip {repo} {artifact['id']}: {type(exc).__name__}")
                continue
            workflow = safe(_workflow_name(repo, run, token))
            manifest = base / repo / workflow / str(run.get("id", "no-run")) / f"{safe(artifact['name'])}.json"
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_text(
                json.dumps(
                    {
                        "repository": f"{OWNER}/{repo}",
                        "artifact_id": artifact["id"],
                        "name": artifact["name"],
                        "created_at": artifact["created_at"],
                        "size_in_bytes": artifact["size_in_bytes"],
                        "workflow_run": run,
                        "files": collapse(files),
                    },
                    indent=2,
                    sort_keys=True,
                )
                + "\n"
            )
            seen.add(str(artifact["id"]))
            copied += 1
            if copied % 50 == 0:
                print(f"{copied} artifacts copied", flush=True)
    index["done"] = {repo: sorted(ids) for repo, ids in done.items()}
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(index, indent=1, sort_keys=True) + "\n")
    return {"artifacts_copied": copied}


_WORKFLOW_NAMES: dict[tuple[str, int], str] = {}


def _workflow_name(repo: str, run: dict, token: str) -> str:
    run_id = run.get("id")
    if not run_id:
        return "unknown"
    key = (repo, run_id)
    if key not in _WORKFLOW_NAMES:
        try:
            info = api(f"/repos/{OWNER}/{repo}/actions/runs/{run_id}", token)
            _WORKFLOW_NAMES[key] = Path(info.get("path") or info.get("name") or "unknown").stem
        except Exception:  # noqa: BLE001
            _WORKFLOW_NAMES[key] = "unknown"
    return _WORKFLOW_NAMES[key]


def archive_branches(root: Path, token: str) -> dict:
    out = {}
    for repo in REPOS:
        url = f"https://x-access-token:{token}@github.com/{OWNER}/{repo}.git"
        listing = subprocess.run(["git", "ls-remote", "--heads", url], capture_output=True, text=True, check=True)
        branches = [line.split("refs/heads/", 1)[1] for line in listing.stdout.splitlines() if "refs/heads/" in line]
        for branch in branches:
            if branch == "main" or branch.startswith(DISPOSABLE) or branch in COPIED_ELSEWHERE:
                continue
            target = root / "data" / "branches" / repo / safe(branch.replace("/", "__"))
            with tempfile.TemporaryDirectory() as tmp:
                if branch in CODE_BRANCHES:
                    # shallow clones: a blobless full clone made format-patch fetch blobs one by one (an hour+)
                    subprocess.run(["git", "clone", "-q", "--depth", "300", "--branch", "main", url, tmp], check=True)
                    subprocess.run(
                        [
                            "git",
                            "-C",
                            tmp,
                            "fetch",
                            "-q",
                            "--depth",
                            "300",
                            "origin",
                            f"+refs/heads/{branch}:refs/remotes/origin/{branch}",
                        ],
                        check=True,
                    )
                    base = subprocess.run(
                        ["git", "-C", tmp, "merge-base", "origin/main", f"origin/{branch}"],
                        capture_output=True,
                        text=True,
                    ).stdout.strip()
                    shutil.rmtree(target, ignore_errors=True)
                    target.mkdir(parents=True)
                    if base:
                        subprocess.run(
                            [
                                "git",
                                "-C",
                                tmp,
                                "format-patch",
                                "-q",
                                "-o",
                                str(target.resolve()),
                                f"{base}..origin/{branch}",
                            ],
                            check=True,
                        )
                    head = subprocess.run(
                        ["git", "-C", tmp, "rev-parse", f"origin/{branch}"], capture_output=True, text=True
                    ).stdout.strip()
                    (target / "BRANCH.json").write_text(
                        json.dumps(
                            {
                                "repository": f"{OWNER}/{repo}",
                                "branch": branch,
                                "head": head,
                                "merge_base_with_main": base,
                                "form": "patch series (git am) against merge_base_with_main",
                            },
                            indent=2,
                        )
                        + "\n"
                    )
                else:
                    subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", branch, url, tmp], check=True)
                    head = subprocess.run(
                        ["git", "-C", tmp, "rev-parse", "HEAD"], capture_output=True, text=True
                    ).stdout.strip()
                    shutil.rmtree(Path(tmp) / ".git")
                    shutil.rmtree(target, ignore_errors=True)
                    shutil.copytree(tmp, target)
                    (target / "BRANCH.json").write_text(
                        json.dumps(
                            {"repository": f"{OWNER}/{repo}", "branch": branch, "head": head, "form": "file snapshot"},
                            indent=2,
                        )
                        + "\n"
                    )
            out[f"{repo}:{branch}"] = "ok"
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--max-artifacts", type=int, default=600)
    parser.add_argument("--skip-branches", action="store_true")
    args = parser.parse_args()
    token = os.environ["GH_TOKEN"]
    result = {}
    if not args.skip_branches:
        result["branches"] = archive_branches(args.root, token)
    result.update(archive_artifacts(args.root, token, args.max_artifacts))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
