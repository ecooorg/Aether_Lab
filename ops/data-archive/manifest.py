"""Manifest of an archive tree: file and row counts so a backup or restore can be verified (Core C2).

Usage:
  manifest.py --root DIR --out FILE [--depth N] [--exclude NAME ...]   write the manifest
  manifest.py --root DIR --out FILE --check                            recompute and compare, exit 1 on a difference

Files are grouped by their first N path segments (default 2). Per group: file count, bytes and, for `.jsonl` files,
the number of non-empty rows. `listing_sha256` hashes the sorted "path size" lines of every file, so a missing,
extra or truncated file changes it. The manifest file itself and `.git` are never counted.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

SKIP_DIRS = {".git"}


def build(root: Path, out: Path, depth: int = 2, exclude: tuple = ()) -> dict:
    root = root.resolve()
    out = out.resolve()
    skip = SKIP_DIRS | set(exclude)
    groups: dict = {}
    listing = hashlib.sha256()
    total_files = total_bytes = total_rows = 0
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root)
        if path == out or any(part in skip for part in rel.parts):
            continue
        size = path.stat().st_size
        rows = 0
        if path.suffix == ".jsonl":
            with path.open("rb") as handle:
                rows = sum(1 for line in handle if line.strip())
        key = "/".join(rel.parts[:depth]) if len(rel.parts) > depth else "/".join(rel.parts[:-1]) or "."
        group = groups.setdefault(key, {"files": 0, "bytes": 0, "jsonl_rows": 0})
        group["files"] += 1
        group["bytes"] += size
        group["jsonl_rows"] += rows
        listing.update(f"{rel.as_posix()} {size}\n".encode())
        total_files += 1
        total_bytes += size
        total_rows += rows
    return {
        "schema": "ecooorg.data-manifest/1",
        "depth": depth,
        "exclude": sorted(exclude),
        "total": {"files": total_files, "bytes": total_bytes, "jsonl_rows": total_rows},
        "listing_sha256": listing.hexdigest(),
        "groups": dict(sorted(groups.items())),
    }


def write(root: Path, out: Path, depth: int = 2, exclude: tuple = ()) -> dict:
    manifest = build(root, out, depth, exclude)
    out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def check(root: Path, out: Path) -> list:
    """Return the list of differences between the stored manifest and the tree (empty when they agree)."""
    stored = json.loads(out.read_text(encoding="utf-8"))
    fresh = build(root, out, stored["depth"], tuple(stored.get("exclude", [])))
    problems = []
    if stored["listing_sha256"] != fresh["listing_sha256"]:
        problems.append("file listing differs")
    for key in sorted(set(stored["groups"]) | set(fresh["groups"])):
        if stored["groups"].get(key) != fresh["groups"].get(key):
            problems.append(f"group {key}: manifest {stored['groups'].get(key)} tree {fresh['groups'].get(key)}")
    if stored["total"] != fresh["total"]:
        problems.append(f"total: manifest {stored['total']} tree {fresh['total']}")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--exclude", nargs="*", default=[])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    root, out = Path(args.root), Path(args.out)
    if args.check:
        problems = check(root, out)
        for problem in problems:
            print(problem, file=sys.stderr)
        print("manifest OK" if not problems else f"{len(problems)} difference(s)")
        return 1 if problems else 0
    manifest = write(root, out, args.depth, tuple(args.exclude))
    print(json.dumps(manifest["total"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
