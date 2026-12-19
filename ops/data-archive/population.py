"""Keep the newest Genesis shadow population readable in data/evolution/genesis/ (Core C2: no data branches).

Aether_Genesis uploads its whole population as the artifact ``genesis-population`` every cycle. The data archive
keeps every artifact zip in ``data/artifacts/``; this also unpacks the newest one into ``data/evolution/genesis/``, so
the Git history of that folder holds every generation and Genesis can fall back to it (``fetch_artifact_store.py``).
Uses ``gh api`` with GH_TOKEN (Actions read on Aether_Genesis).
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = "ecooorg/Aether_Genesis"
NAME = "genesis-population"
STAMP = "ARTIFACT.json"


def gh(path: str) -> bytes:
    done = subprocess.run(["gh", "api", path], capture_output=True, timeout=180, check=False)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.decode("utf-8", "replace").strip()[:300])
    return done.stdout


def refresh(target: Path, api=gh) -> str:
    listing = json.loads(api(f"repos/{REPO}/actions/artifacts?name={NAME}&per_page=20"))
    alive = [a for a in listing.get("artifacts", []) if not a.get("expired")]
    if not alive:
        return "no artifact"
    newest = max(alive, key=lambda a: (str(a.get("created_at") or ""), int(a.get("id") or 0)))
    stamp = target / STAMP
    if stamp.exists() and json.loads(stamp.read_text()).get("artifact_id") == newest["id"]:
        return "unchanged"
    blob = api(f"repos/{REPO}/actions/artifacts/{newest['id']}/zip")
    fresh = target.with_name(target.name + ".new")
    shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(blob)) as bundle:
        for info in bundle.infolist():
            path = (fresh / info.filename).resolve()
            if info.is_dir() or not str(path).startswith(str(fresh.resolve()) + os.sep):
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(bundle.read(info))
    run = newest.get("workflow_run") or {}
    (fresh / STAMP).write_text(
        json.dumps(
            {
                "artifact_id": newest["id"],
                "created_at": newest.get("created_at"),
                "run_id": run.get("id"),
                "head_sha": run.get("head_sha"),
            },
            indent=2,
        )
        + "\n"
    )
    shutil.rmtree(target, ignore_errors=True)
    fresh.rename(target)
    return f"updated from artifact {newest['id']}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", type=Path, default=Path("data/evolution/genesis"))
    args = parser.parse_args(argv)
    try:
        print("genesis population:", refresh(args.target))
    except (RuntimeError, ValueError, zipfile.BadZipFile) as error:
        print(f"genesis population: not refreshed ({error})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
