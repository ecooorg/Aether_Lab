#!/usr/bin/env python3
"""Size limits (owner decision 2026-12-21): at a limit this repository's evolution pauses.

``repo_mb``: all tracked files (code, documents, configs; no ``.git``, no ``data/``).
``data_repo_mb``: the private ecooorg/Aether-data as GitHub reports it (checked when
ECOOORG_DATA_TOKEN is set). The owner raises a number in config/size_limits.json to
continue. Prints the status as JSON; exit code 3 means paused (one issue mentions the owner).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "size_limits.json"
MB = 1024 * 1024
TITLE = "Paused: a size limit was reached"


def limits() -> dict[str, float]:
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    return {"repo_mb": float(data.get("repo_mb", 500)), "data_repo_mb": float(data.get("data_repo_mb", 1024))}


def tracked_mb() -> float:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=False).stdout
    total = 0
    for name in out.decode("utf-8", "replace").split("\0"):
        if name and not name.startswith("data/"):
            try:
                total += (ROOT / name).stat().st_size
            except OSError:
                pass
    return total / MB


def data_repo_mb(token: str) -> float | None:
    request = urllib.request.Request(
        "https://api.github.com/repos/ecooorg/Aether-data",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 - fixed https host
            return json.load(response)["size"] / 1024
    except Exception:  # noqa: BLE001 - an unreadable size never pauses by itself
        return None


def status() -> dict:
    cap = limits()
    seen = {"repo_mb": tracked_mb()}
    token = os.environ.get("ECOOORG_DATA_TOKEN", "")
    if token and (size := data_repo_mb(token)) is not None:
        seen["data_repo_mb"] = size
    reasons = [f"{key} {value:.1f} MB >= {cap[key]:g} MB" for key, value in seen.items() if value >= cap[key]]
    return {
        "paused": bool(reasons),
        "reasons": reasons,
        "sizes_mb": {k: round(v, 2) for k, v in seen.items()},
        "limits_mb": cap,
    }


def notify_once(state: dict) -> None:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or not state["paused"]:
        return
    listing = subprocess.run(
        ["gh", "api", f"repos/{repo}/issues?state=open&per_page=50", "--jq", ".[].title"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if TITLE in listing.stdout.splitlines():
        return
    body = (
        "@ecooorg Evolution here is paused: " + "; ".join(state["reasons"]) + ". Raise the number in "
        "config/size_limits.json (or clean up) to continue; nothing resumes without that."
    )
    subprocess.run(
        ["gh", "api", "-X", "POST", f"repos/{repo}/issues", "-f", f"title={TITLE}", "-f", f"body={body}"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


if __name__ == "__main__":
    result = status()
    print(json.dumps(result))
    if result["paused"]:
        notify_once(result)
    sys.exit(3 if result["paused"] else 0)
