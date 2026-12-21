"""One-off migration to the size policy of Owner decision 2026-12-19 (see slices.py): turns the old per-run object
store into daily slices and drops what is kept elsewhere. Safe to run again; prints what it did.

Usage: compact_legacy.py --root .
"""

from __future__ import annotations

import argparse
import json
import shutil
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

DUPLICATE_BRANCH_DIRS = ("workflow-logs", "ace-ledger", "lab-ledger", "archive")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    root = parser.parse_args(argv).root
    base = root / "data" / "artifacts"
    objects = base / "objects"
    manifests = sorted(base.glob("*/*/*/*.json"))
    newest: dict = {}
    loaded = {}
    for path in manifests:
        meta = json.loads(path.read_text())
        loaded[path] = meta
        family = artifact_family(meta["name"])
        repo = meta["repository"].split("/")[1]
        for filename in meta["files"]:
            if family in SLICE_ARTIFACTS and filename in SLICE_FILES:
                key = (repo, family, filename, meta["created_at"][:10])
                if key not in newest or meta["created_at"] > newest[key][0]:
                    newest[key] = (meta["created_at"], path)
    slices = 0
    for (repo, family, filename, day), (_, path) in newest.items():
        sha = loaded[path]["files"][filename]["sha256"]
        source = objects / sha[:2] / sha
        if source.exists():
            write_slice(slice_dir(root, repo, family, filename), day, source.read_bytes())
            slices += 1
    kept = set()
    for path, meta in loaded.items():
        family = artifact_family(meta["name"])
        repo = meta["repository"].split("/")[1]
        for filename, entry in meta["files"].items():
            if family.startswith(SKIP_ARTIFACTS):
                entry.update(stored=False, note="log artifact: the logs are archived under data/logs")
            elif family in SLICE_ARTIFACTS and filename in SLICE_FILES:
                day = meta["created_at"][:10]
                if newest[(repo, family, filename, day)][1] == path:
                    entry["slice"] = slice_dir(root, repo, family, filename).relative_to(root).as_posix() + f"/{day}.xz"
                entry["stored"] = False
            elif entry.get("stored") and (reason := dropped(family, filename, entry.get("size", 0))):
                entry.update(stored=False, note=reason)
            elif entry.get("stored"):
                kept.add(entry["sha256"])
        meta["files"] = collapse(meta["files"])
        path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    removed = 0
    for obj in list(objects.glob("*/*")):
        if obj.name not in kept:
            obj.unlink()
            removed += 1
    for sub in objects.glob("*"):
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()
    for repo_dir in (root / "data" / "branches").glob("*"):
        for name in DUPLICATE_BRANCH_DIRS:
            shutil.rmtree(repo_dir / name, ignore_errors=True)
        for branch in repo_dir.glob("aether-test-evolution__*"):
            shutil.rmtree(branch, ignore_errors=True)
    archive = root / "data" / "archive"
    for item in archive.glob("*"):
        if item.name != "README.md":
            item.unlink()
    if (archive / "README.md").exists():
        (archive / "README.md").write_text(
            "# Retired labs\n\nEvolution_Lab and Cognitive_Lab are archived (read-only) repositories on GitHub; their "
            "complete archives were removed from here on 2026-12-19 to keep Aether_Lab below 100 MB (Owner decision). "
            "Successor: ecooorg/Aether_Lab (this repository).\n"
        )
    print(json.dumps({"slices_written": slices, "objects_removed": removed, "objects_kept": len(kept)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
