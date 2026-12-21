"""One source for the project version: ``ace.__version__``.

``pyproject.toml`` reads it (``dynamic = ["version"]``); the places in the documentation that state the current version are
rewritten from it by ``python -m ace.versioning --write`` and checked by ``python -m ace.versioning`` (and by a test), so
a version bump is one edit plus one command and a document can no longer lag behind.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from ace import __version__

ROOT = Path(__file__).resolve().parents[1]
# (file, pattern with exactly one group around the version number)
CARRIERS: list[tuple[str, str]] = [
    ("README.md", r"## What is here \(version (\d+\.\d+\.\d+)"),
    ("docs/ACE_ROADMAP.md", r"Version convention: (\d+\.\d+\.\d+) now"),
]
CHANGELOG = ("CHANGELOG.md", r"(?m)^## (\d+\.\d+\.\d+) - ")  # the newest entry names the current version


def stated(root: Path = ROOT) -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    for name, pattern in CARRIERS:
        match = re.search(pattern, (root / name).read_text(encoding="utf-8"))
        found[name] = match.group(1) if match else None
    match = re.search(CHANGELOG[1], (root / CHANGELOG[0]).read_text(encoding="utf-8"))
    found[CHANGELOG[0] + " (newest entry)"] = match.group(1) if match else None
    return found


def check(root: Path = ROOT) -> list[str]:
    return [f"{name} says {value}, the source says {__version__}" for name, value in stated(root).items() if value != __version__]


def write(root: Path = ROOT) -> list[str]:
    """Rewrite the documentation carriers; the changelog is history and is never rewritten."""
    changed = []
    for name, pattern in CARRIERS:
        path = root / name
        text = path.read_text(encoding="utf-8")
        match = re.search(pattern, text)
        if match and match.group(1) != __version__:
            path.write_text(text[: match.start(1)] + __version__ + text[match.end(1):], encoding="utf-8")
            changed.append(name)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("--write", action="store_true", help="rewrite the documentation carriers from ace.__version__")
    args = parser.parse_args(argv)
    if args.write:
        print("rewritten:", ", ".join(write()) or "nothing")
    problems = check()
    print("\n".join(problems) or f"version {__version__} is consistent")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
