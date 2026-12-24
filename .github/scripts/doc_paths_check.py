#!/usr/bin/env python3
"""Fail when a Markdown document names a repository file that does not exist.

Published by ecooorg/Aether (mirror-assets/doc_paths_check.py); edit it there, not in a mirror.
Checks relative links and back-quoted paths such as `scripts/tool.py` in tracked Markdown files.
A line that says the file is gone, or that names the repository it lives in, is not a claim
about this checkout.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

# copies of other trees, inert proposals, and rule sources written for another repository
SKIPPED_TREES = ("twin_genesis/", "twin_revers/", "twin_generations/", "arena_target/",
                 "docs/strategic-injections/", "agents/", "archive/")
# files that shared documents mention by path but that live in one repository only
ELSEWHERE = {
    "config/projects.json": "Aether_Lab",
    "docs/SYNC_EVIDENCE.json": "Aether",
    "scripts/memory_store.py": "Aether_Reverse",
    "scripts/publish.py": "Aether",
}
NOT_A_CLAIM = re.compile(
    r"ecooorg/|Aether_(?:Genesis|Reverse|Lab)|Aether-data|\*\*(?:Genesis|Reverse|Lab):\*\*"
    r"|retired|removed|superseded|deleted|historical|formerly"
    r"|absent|must not|not exist|no longer|\bNo `|Lab's|Genesis's|Reverse's", re.IGNORECASE)
LINK = re.compile(r"\]\((?!https?:|#|mailto:)([^)#\s]+)")
PATH = re.compile(r"`((?:\.?[\w-]+/)+[\w.-]+\.(?:py|yml|yaml|ts|mjs|js|json|md|sh|toml|sql))`")


def findings(root: Path) -> list[str]:
    listing = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"], text=True)
    files = {name for name in listing.split("\0") if name}
    top = {name.split("/")[0] for name in files if "/" in name}
    problems = []
    for name in sorted(files):
        path = root / name
        if not name.endswith(".md") or name.startswith(SKIPPED_TREES) or not path.is_file():
            continue
        # a document inside a subproject may name paths from that subproject's own root
        parts = name.split("/")[:-1]
        bases = ["", *("/".join(parts[:depth + 1]) + "/" for depth in range(len(parts)))]
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for target in LINK.findall(line):
                if not (path.parent / target).exists():
                    problems.append(f"{name}:{number}: broken link {target}")
            if NOT_A_CLAIM.search(line):
                continue
            for target in PATH.findall(line):
                if target.split("/")[0] in top and target not in ELSEWHERE \
                        and not any(base + target in files for base in bases):
                    problems.append(f"{name}:{number}: no such file {target}")
    return problems


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    problems = findings(root)
    print("\n".join(problems) if problems else "Document links and paths are valid.")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
