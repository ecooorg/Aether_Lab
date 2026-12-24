"""Keep Aether_Lab below its size budget (Owner decision 2026-12-19, Core C2 exception for this repository).

* thins the slices (see slices.py);
* run artifacts (``data/artifacts``): every run of the last 3 days keeps its stored files; older runs keep them only
  for the newest run of a family per kept slice day (weekly up to 38 days, monthly beyond, as for slices); the
  manifest of every run stays, with the hash and size of each file;
* workflow logs: a failed run is kept in full for --log-days days (7), a successful, cancelled or skipped run for 2
  days; afterwards only its line in ``_index/<day>.tsv`` stays (run id, workflow, conclusion, time), kept for ever.

Usage: prune.py --root . [--budget-mb 40] [--log-days 7] [--ok-log-days 2]
"""

from __future__ import annotations

import argparse
import json
import re
import zlib
from datetime import UTC, datetime, timedelta
from pathlib import Path

import compact
from slices import prune_slices

LOG_NAME = re.compile(r"^\d+-a\d+-([a-z_]+)\.(log|summary|header)(\.gz)?$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def prune_logs(root: Path, today, keep_days: int, ok_days: int = 2) -> dict:
    removed = 0
    freed = 0
    fail_cutoff = today - timedelta(days=keep_days)
    ok_cutoff = today - timedelta(days=ok_days)
    for log in (root / "data" / "logs").rglob("*"):
        match = LOG_NAME.match(log.name)
        if not log.is_file() or not match or not DAY.match(log.parent.name):
            continue
        cutoff = fail_cutoff if match.group(1) in ("failure", "timed_out") else ok_cutoff
        if datetime.strptime(log.parent.name, "%Y-%m-%d").date() < cutoff:
            freed += log.stat().st_size
            log.unlink()
            removed += 1
            if not any(log.parent.iterdir()):
                log.parent.rmdir()
    return {"log_files_removed": removed, "log_bytes_freed": freed}


def prune_objects(root: Path, today=None) -> dict:
    """Delete only content-addressed objects absent from every artifact manifest.

    A SHA remains a reference even when a manifest marks the payload as not stored:
    that marker describes archival availability, not permission to erase evidence.
    Parse every manifest before deleting anything; malformed JSON fails closed.
    """
    import hashlib

    base = root / "data" / "artifacts"
    if not base.is_dir() and (root / "artifacts").is_dir():
        base = root / "artifacts"
    referenced: set[str] = set()
    manifests = sorted(
        path for path in base.rglob("*.json")
        if "objects" not in path.relative_to(base).parts and path.name != "index.json"
    )
    packed = sorted((base / compact.DAYS).rglob("*.jsonl"))
    documents = [(path, json.loads(path.read_text(encoding="utf-8"))) for path in manifests]
    documents += [(path, meta) for path in packed for meta in compact.day_rows(path).values()]
    for path, meta in documents:

        def collect(value, manifest_path):
            if isinstance(value, dict):
                digest = value.get("sha256")
                if digest is not None:
                    if not isinstance(digest, str) or len(digest) != 64:
                        raise ValueError(f"invalid sha256 reference in manifest: {manifest_path}")
                    try:
                        int(digest, 16)
                    except ValueError as exc:
                        raise ValueError(f"invalid sha256 reference in manifest: {manifest_path}") from exc
                    referenced.add(digest.lower())
                for child in value.values():
                    collect(child, manifest_path)
            elif isinstance(value, list):
                for child in value:
                    collect(child, manifest_path)

        collect(meta, path)

    objects = base / "objects"
    deltas = sorted(objects.rglob("*.delta"))
    # A base stays for as long as a referenced delta is built on it.
    referenced |= {
        compact.delta_base(base, delta.name[:64]) for delta in deltas if delta.name[:64] in referenced
    }
    orphan_deltas = [delta for delta in deltas if delta.name[:64] not in referenced]
    for delta in orphan_deltas:
        compact.object_bytes(base, delta.name[:64])  # a delta that cannot be reproduced fails closed
    candidates = sorted(path for path in objects.rglob("*") if path.is_file())
    removed = freed = 0
    for delta in orphan_deltas:
        freed += delta.stat().st_size
        delta.unlink()
        removed += 1
    candidates = [path for path in candidates if path.exists()]
    for obj in candidates:
        if len(obj.name) != 64:
            continue
        try:
            int(obj.name, 16)
        except ValueError:
            continue
        if obj.name.lower() in referenced:
            continue
        # Verify the content-addressed filename before deletion; mismatches fail closed.
        digest = hashlib.sha256(obj.read_bytes()).hexdigest()
        if digest != obj.name.lower():
            raise ValueError(f"object hash mismatch; refusing reconciliation: {obj}")
        freed += obj.stat().st_size
        obj.unlink()
        removed += 1

    for sub in sorted(objects.rglob("*"), reverse=True):
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()
    return {
        "manifests_scanned": len(documents),
        "objects_scanned": len(candidates),
        "objects_referenced": len(referenced),
        "objects_removed": removed,
        "object_bytes_freed": freed,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--budget-mb", type=int, default=40)
    parser.add_argument("--log-days", type=int, default=7)
    parser.add_argument("--ok-log-days", type=int, default=2)
    parser.add_argument("--objects-only", action="store_true", help="reconcile only unreferenced artifact objects")
    args = parser.parse_args(argv)
    if args.objects_only:
        result = prune_objects(args.root)
    else:
        today = datetime.now(UTC).date()
        result = prune_slices(args.root, today, args.budget_mb * 1024 * 1024)
        result.update(prune_logs(args.root, today, args.log_days, args.ok_log_days))
        result.update(prune_objects(args.root, today))
        files = [f for f in (args.root / "data").rglob("*") if f.is_file()]
        result["data_mb"] = round(sum(f.stat().st_size for f in files) / 1e6, 1)
        # The budget is what the Owner downloads (ZIP of main) and what GitHub stores: compressed bytes.
        packed = sum(len(zlib.compress(f.read_bytes(), 6)) for f in files)
        result["data_packed_mb"] = round(packed / 1e6, 1)
        if packed > 80e6:
            print(f"::warning::data/ packs to {packed / 1e6:.0f} MB; the repository budget is 100 MB (Core C2)")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
