"""Pull project submissions from the artifacts of each project's submission workflow (Core C2: no data branches).

A project uploads the ``lab-submission@1`` files of every run as the artifact ``lab-submissions`` of its submission
workflow (``intake_workflow`` in ``config/projects.json``). This downloads that artifact from the newest successful
runs into ``<out>/<project>/submissions/``, the layout ``polygon.collect take`` reads; already taken files are skipped
there by digest. Read-only: needs a token with Actions read on the project repositories (``GH_TOKEN``). The artifacts
themselves are kept permanently in ``data/artifacts/`` by the data archive.

The cross-arena uses the same mechanism for ``arena-patch@1`` files: the artifact ``lab-arena-patches`` of the workflow
named by ``arena_intake_workflow`` (``--arena``).
"""

from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ARTIFACT = "lab-submissions"
WORKFLOW_KEY = "intake_workflow"
MAX_FILE_BYTES = 64 * 1024


def gh(path: str) -> bytes:
    done = subprocess.run(["gh", "api", path], capture_output=True, timeout=180, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"{path}: {done.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return done.stdout


def pull(
    config: Path, out: Path, runs: int, api=gh, artifact: str | None = None, workflow_key: str | None = None
) -> dict[str, int]:
    artifact_name = artifact or ARTIFACT
    key_name = workflow_key or WORKFLOW_KEY
    projects = json.loads(config.read_text(encoding="utf-8"))["projects"]
    counts: dict[str, int] = {}
    for key, row in sorted(projects.items()):
        workflow = row.get(key_name)
        if not workflow:
            continue
        target = out / key / "submissions"
        target.mkdir(parents=True, exist_ok=True)
        counts[key] = 0
        try:
            listing = json.loads(
                api(f"repos/{row['repository']}/actions/workflows/{workflow}/runs?status=success&per_page={runs}")
            )
        except RuntimeError as error:
            print(f"{key}: runs not readable: {error}")
            continue
        for run in listing.get("workflow_runs", []):
            try:
                artifacts = json.loads(api(f"repos/{row['repository']}/actions/runs/{run['id']}/artifacts"))
            except RuntimeError:
                continue
            for item in artifacts.get("artifacts", []):
                if item.get("name") != artifact_name or item.get("expired"):
                    continue
                try:
                    blob = api(f"repos/{row['repository']}/actions/artifacts/{item['id']}/zip")
                except RuntimeError:
                    continue
                with zipfile.ZipFile(io.BytesIO(blob)) as bundle:
                    for info in bundle.infolist():
                        name = Path(info.filename).name
                        if info.is_dir() or not name.endswith(".json") or info.file_size > MAX_FILE_BYTES:
                            continue
                        path = target / name
                        if not path.exists():
                            path.write_bytes(bundle.read(info))
                            if run.get("created_at"):  # collect takes the newest run first
                                made = datetime.fromisoformat(run["created_at"].replace("Z", "+00:00")).timestamp()
                                os.utime(path, (made, made))
                            counts[key] += 1
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/projects.json"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runs", type=int, default=24, help="newest successful runs per project to read")
    parser.add_argument("--arena", action="store_true", help="pull arena-patch@1 files (lab-arena-patches) instead")
    args = parser.parse_args(argv)
    if args.arena:
        counts = pull(
            args.config, args.out, args.runs, artifact="lab-arena-patches", workflow_key="arena_intake_workflow"
        )
    else:
        counts = pull(args.config, args.out, args.runs)
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
