"""Collect project submissions from each project's public ``lab-submissions`` branch (pull model).

The lab never receives credentials from a project and a project needs none for the lab: each project commits
``submissions/*.json`` (``lab-submission@1``) to its own branch; the lab clones it read-only, takes at most
``intake_per_project`` files it has not taken before (by file digest, recorded in ``intake.json`` on lab-ledger)
and evaluates them like its own proposals. A file whose ``project`` field names another project is ignored.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from . import submission
from .propose import load_config

SCHEMA = "lab-intake@1"


def collect(projects_dir: Path, intake_file: Path, out: Path, cap: int) -> dict[str, Any]:
    taken: dict[str, list[str]] = {}
    if intake_file.exists():
        data = json.loads(intake_file.read_text(encoding="utf-8"))
        taken = {k: list(v) for k, v in data.get("taken", {}).items()}
    out.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"schema": SCHEMA, "taken": {}, "ignored": {}}
    for project in sorted(submission.projects()):
        folder = projects_dir / project / "submissions"
        if not folder.is_dir():
            continue
        seen = set(taken.get(project, []))
        new: list[str] = []
        ignored = 0
        for path in sorted(folder.glob("*.json")):
            if len(new) >= cap:
                break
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
                new.append(digest)
                continue
            (out / f"project-{project}-{len(new):03d}.json").write_bytes(raw)
            new.append(digest)
        report["taken"][project] = new
        report["ignored"][project] = ignored
    return report


def merge_intake(intake_file: Path, report: dict[str, Any]) -> None:
    data: dict[str, Any] = {"schema": SCHEMA, "taken": {}}
    if intake_file.exists():
        data = json.loads(intake_file.read_text(encoding="utf-8"))
    for project, digests in report["taken"].items():
        known = data["taken"].setdefault(project, [])
        known.extend(d for d in digests if d not in known)
    intake_file.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    take = sub.add_parser("take")
    take.add_argument("--projects-dir", type=Path, required=True)
    take.add_argument("--intake", type=Path, required=True)
    take.add_argument("--out", type=Path, required=True)
    merge = sub.add_parser("merge")
    merge.add_argument("--intake", type=Path, required=True)
    merge.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "take":
        report = collect(args.projects_dir, args.intake, args.out, int(load_config()["intake_per_project"]))
        (args.out / "intake-report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        print(json.dumps({k: len(v) for k, v in report["taken"].items()}))
    else:
        merge_intake(args.intake, json.loads(args.report.read_text(encoding="utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
