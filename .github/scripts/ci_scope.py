"""Decide whether a push needs the slow ACE tests of Lab CI (they take most of its time).

The slow tests exercise ``polygon/``, ``cognitive/`` and their configuration. They are skipped only when every
file changed since the last successful Lab CI run on main is known not to affect them. Anything unknown, an
unreadable comparison, a manual or scheduled run and a pull request all get the full run.

Reads GITHUB_EVENT_NAME, GITHUB_REPOSITORY, GITHUB_SHA and GH_TOKEN; writes ``heavy=true|false``.
"""

from __future__ import annotations

import json
import os
import subprocess

LIGHT_FOLDERS = ("data/", "docs/", "ops/", "scripts/", "tests/", ".github/")
LIGHT_FILES = ("VERSION", "LICENSE", "NEXT.md", "AGENTS.md", "README.md", "execution-register.json", "AETHER_SYNC_LOCK.json")
# Inside the light folders, what the slow tests or this decision depend on.
HEAVY_EXCEPTIONS = (
    "tests/test_ace_bridge.py",
    "tests/conftest.py",
    ".github/workflows/main.yml",
    ".github/scripts/ci_scope.py",
)
COMPARE_FILE_LIMIT = 300  # GitHub lists at most this many files in a comparison


def needs_heavy(paths: list[str]) -> bool:
    return any(
        path in HEAVY_EXCEPTIONS or not (path in LIGHT_FILES or path.startswith(LIGHT_FOLDERS)) for path in paths
    )


def gh(path: str) -> dict:
    return json.loads(subprocess.run(["gh", "api", path], capture_output=True, check=True, timeout=60).stdout)


def decide(event: str, repository: str, sha: str, api=gh) -> bool:
    if event != "push":
        return True
    try:
        runs = api(f"repos/{repository}/actions/workflows/main.yml/runs?branch=main&status=success&per_page=1")
        base = runs["workflow_runs"][0]["head_sha"]
        comparison = api(f"repos/{repository}/compare/{base}...{sha}")
        files = comparison["files"]
        if comparison["status"] not in ("ahead", "identical") or len(files) >= COMPARE_FILE_LIMIT:
            return True
        return needs_heavy([p for f in files for p in (f["filename"], f.get("previous_filename")) if p])
    except (subprocess.SubprocessError, KeyError, IndexError, ValueError):
        return True


if __name__ == "__main__":
    env = os.environ
    print(f"heavy={str(decide(env['GITHUB_EVENT_NAME'], env['GITHUB_REPOSITORY'], env['GITHUB_SHA'])).lower()}")
