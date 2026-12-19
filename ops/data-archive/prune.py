"""Keep Aether_Lab below its size budget (Owner decision 2026-12-19, Core C2 exception for this repository).

* thins the slices (see slices.py);
* workflow logs: a failed run is kept in full for --log-days days (7), a successful, cancelled or skipped run for 2
  days; afterwards only its line in ``_index/<day>.tsv`` stays (run id, workflow, conclusion, time), kept for ever.

Usage: prune.py --root . [--budget-mb 40] [--log-days 7] [--ok-log-days 2]
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from slices import prune_slices

LOG_NAME = re.compile(r"^\d+-a\d+-([a-z_]+)\.log(\.gz)?$")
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
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
