"""Collect project submissions (pull model; Core C2: no data branches).

The lab never receives credentials from a project and a project needs none for the lab: each project uploads its
``lab-submission@1`` files as the artifact ``lab-submissions`` of its submission workflow (``intake_workflow``);
``ops/pull_submissions.py`` downloads them read-only into ``<projects>/<project>/submissions/``; this takes at most
``intake_per_project`` files it has not taken before (by file digest, recorded in ``intake.json`` on lab-ledger)
and evaluates them like its own proposals. A file whose ``project`` field names another project is ignored.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import submission
from .propose import load_config

SCHEMA = "lab-intake@1"
MAX_FILE_BYTES = 64 * 1024  # a submission holds one source of at most 8 KiB plus metadata


Verifier = Callable[[str, str], bool | None]


def github_commit_exists(repository: str, sha: str, branch: str = "main") -> bool | None:
    """True if the commit is in the history of ``branch`` of the repository (GitHub compare: the branch is identical
    to or ahead of the commit), False if GitHub says the commit is missing or not on that branch, None if GitHub
    cannot be asked. The default branch of the projects is ``main``: their generators run from it."""
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repository}/compare/{sha}...{branch}", headers=headers
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - fixed https host
            status = json.loads(response.read().decode("utf-8")).get("status")
    except urllib.error.HTTPError as error:
        return False if error.code in (404, 422) else None
    except (OSError, ValueError):
        return None
    return status in ("identical", "ahead")


def collect(
    projects_dir: Path, intake_file: Path, out: Path, cap: int, verify: Verifier = github_commit_exists
) -> dict[str, Any]:
    """Per project one status (audit 2026-12-14): branch_missing, no_new_submission, invalid_only or taken."""
    taken: dict[str, list[str]] = {}
    if intake_file.exists():
        data = json.loads(intake_file.read_text(encoding="utf-8"))
        taken = {k: list(v) for k, v in data.get("taken", {}).items()}
    out.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"schema": SCHEMA, "taken": {}, "ignored": {}, "status": {}, "invalid": {}}
    projects = submission.projects()
    for project in sorted(projects):
        if not projects[project].get("intake_workflow"):
            continue
        folder = projects_dir / project / "submissions"
        if not (projects_dir / project).is_dir():
            report["status"][project] = "branch_missing"
            continue
        if not folder.is_dir():
            report["status"][project] = "no_new_submission"
            continue
        seen = set(taken.get(project, []))
        new: list[str] = []
        ignored = 0
        reasons: list[str] = []
        written = 0
        # Newest run first (the file time is the run's time, set by ops/pull_submissions.py): an agent learns from
        # verdicts on what it does now. Taken oldest first, a backlog kept every verdict 17 hours old (2026-12-24).
        for path in sorted(folder.glob("*.json"), key=lambda p: (-int(p.stat().st_mtime), p.name)):
            if len(new) >= cap:
                break
            if path.stat().st_size > MAX_FILE_BYTES:  # checked before the file is read
                ignored += 1
                reasons.append(f"{path.name}: larger than {MAX_FILE_BYTES} bytes")
                new.append(f"oversize:{path.name}:{path.stat().st_size}")
                continue
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            try:
                document = json.loads(raw)
            except json.JSONDecodeError:
                ignored += 1
                new.append(digest)
                continue
            if not isinstance(document, dict) or document.get("project") != project:
                ignored += 1
                reasons.append(f"{path.name}: names another project")
                new.append(digest)
                continue
            try:
                submission.parse({k: v for k, v in document.items() if k != "provenance"})
            except submission.SubmissionError as error:
                ignored += 1
                reasons.append(f"{path.name}: {error}")
                new.append(digest)
                continue
            repository = projects[project]["repository"]
            exists = verify(repository, str(document["project_sha"]))
            if exists is None:  # GitHub could not be asked: the file is not taken and is tried again next session
                seen.discard(digest)
                reasons.append(f"{path.name}: commit could not be verified now; retried next session")
                continue
            if exists is False:
                ignored += 1
                sha = str(document["project_sha"])[:12]
                reasons.append(f"{path.name}: commit {sha} is not in the history of main of {repository}")
                new.append(digest)
                continue
            document["provenance"] = {
                "repository": repository,
                "ref": "main",
                "commit_verified": True,
                "file_sha256": digest,
            }
            (out / f"project-{project}-{len(new):03d}.json").write_text(json.dumps(document, indent=2) + "\n")
            new.append(digest)
            written += 1
        report["taken"][project] = new
        report["ignored"][project] = ignored
        report["invalid"][project] = reasons
        report["status"][project] = "taken" if written else "invalid_only" if new else "no_new_submission"
    return report


def merge_intake(intake_file: Path, report: dict[str, Any]) -> None:
    data: dict[str, Any] = {"schema": SCHEMA, "taken": {}}
    if intake_file.exists():
        data = json.loads(intake_file.read_text(encoding="utf-8"))
    for project, digests in report["taken"].items():
        known = data["taken"].setdefault(project, [])
        known.extend(d for d in digests if d not in known)
    data["last_status"] = report.get("status", {})  # what the last collection found per project
    data["last_invalid"] = report.get("invalid", {})
    intake_file.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def verify_manual(path: Path, verify: Verifier = github_commit_exists) -> str:
    """Manual intake (audit 2026-12-14): provenance claimed in the file is discarded and written by the lab. A
    participant's commit must be on main of its repository; the lab's own commit is the running workflow's."""
    if path.stat().st_size > MAX_FILE_BYTES:
        return f"larger than {MAX_FILE_BYTES} bytes"
    original = path.read_bytes()  # file_sha256 is the digest of the bytes as received, as in the collector
    document = json.loads(original)
    if not isinstance(document, dict):
        return "not a JSON object"
    document.pop("provenance", None)
    projects = submission.projects()
    project = document.get("project")
    if project not in projects:
        return "unknown project"
    if projects[project].get("role") == "participant":
        exists = verify(projects[project]["repository"], str(document.get("project_sha", "")))
        if exists is not True:
            return "commit not verified on main of " + projects[project]["repository"]
        document["provenance"] = {
            "repository": projects[project]["repository"],
            "ref": "main",
            "commit_verified": True,
            "file_sha256": hashlib.sha256(original).hexdigest(),
        }
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    take = sub.add_parser("take")
    take.add_argument("--projects-dir", type=Path, required=True)
    take.add_argument("--intake", type=Path, required=True)
    take.add_argument("--out", type=Path, required=True)
    manual = sub.add_parser("verify-manual")
    manual.add_argument("--file", type=Path, required=True)
    merge = sub.add_parser("merge")
    merge.add_argument("--intake", type=Path, required=True)
    merge.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "verify-manual":
        problem = verify_manual(args.file)
        if problem:
            print(f"refused: {problem}")
            return 2
        return 0
    if args.command == "take":
        report = collect(args.projects_dir, args.intake, args.out, int(load_config()["intake_per_project"]))
        (args.out / "intake-report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        print(json.dumps({k: len(v) for k, v in report["taken"].items()}))
    else:
        merge_intake(args.intake, json.loads(args.report.read_text(encoding="utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
