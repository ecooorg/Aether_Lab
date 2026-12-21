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

from slices import DAILY_DAYS, artifact_family, keep_days, prune_slices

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


def prune_objects(root: Path, today) -> dict:
    base = root / "data" / "artifacts"
    groups: dict = {}
    loaded = {}
    for path in base.glob("*/*/*/*.json"):
        meta = json.loads(path.read_text())
        loaded[path] = meta
        key = (meta["repository"], artifact_family(meta["name"]))
        groups.setdefault(key, []).append(path)
    thinned = 0
    for paths in groups.values():
        days = sorted({loaded[p]["created_at"][:10] for p in paths})
        keep = keep_days(days, today)
        newest: dict = {}
        for p in paths:
            day = loaded[p]["created_at"][:10]
            if day not in newest or loaded[p]["created_at"] > loaded[newest[day]]["created_at"]:
                newest[day] = p
        for p in paths:
            meta = loaded[p]
            day = meta["created_at"][:10]
            if (today - datetime.strptime(day, "%Y-%m-%d").date()).days <= DAILY_DAYS:
                continue
            if day in keep and newest[day] == p:
                continue
            changed = False
            for entry in meta["files"].values():
                if entry.get("stored"):
                    entry.update(stored=False, note="thinned by age (size budget; tiers as for slices)")
                    changed = True
            if changed:
                p.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
                thinned += 1
    referenced = {e["sha256"] for m in loaded.values() for e in m["files"].values() if e.get("stored")}
    removed = freed = 0
    for obj in (base / "objects").glob("*/*"):
        if obj.name not in referenced:
            freed += obj.stat().st_size
            obj.unlink()
            removed += 1
    for sub in (base / "objects").glob("*"):
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()
    return {"artifact_runs_thinned": thinned, "objects_removed": removed, "object_bytes_freed": freed}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--budget-mb", type=int, default=40)
    parser.add_argument("--log-days", type=int, default=7)
    parser.add_argument("--ok-log-days", type=int, default=2)
    args = parser.parse_args(argv)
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
