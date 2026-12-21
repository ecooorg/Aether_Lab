"""Stop rules of the session chain (0.8.0, ported in spirit from Evolution_Lab's conductor).

Before a session dispatches the next one, and before the watchdog restarts a broken chain, both ask ``decide``:
- switched off in config/conductor.json -> stop;
- ``max_failure_streak`` failed sessions in a row -> stop (the hourly health check then opens an issue for the owner);
- ``max_sessions_per_24h`` sessions started in the last 24 hours -> wait one gap and try again;
- another session already queued or waiting -> do nothing (the chain never forks).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .propose import load_config

ACTIVE = {"queued", "in_progress", "waiting", "pending", "requested"}


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def failure_streak(runs: list[dict[str, Any]], exclude: int = 0) -> int:
    streak = 0
    for run in sorted(
        (r for r in runs if r.get("status") == "completed" and r.get("id") != exclude),
        key=lambda r: r["created_at"],
        reverse=True,
    ):
        if run.get("conclusion") in ("failure", "timed_out", "startup_failure"):
            streak += 1
        elif run.get("conclusion") == "success":
            break
    return streak


def decide(config: dict[str, Any], runs: list[dict[str, Any]], now: datetime, current_id: int = 0) -> dict[str, Any]:
    if not config["enabled"]:
        return {"dispatch": False, "reason": "conductor disabled in config/conductor.json"}
    if any(r.get("status") in ACTIVE and r.get("id") != current_id for r in runs):
        return {"dispatch": False, "reason": "another session is already queued or running"}
    streak = failure_streak(runs, current_id)
    if streak >= int(config["max_failure_streak"]):
        return {"dispatch": False, "reason": f"{streak} failed sessions in a row; fix the cause, then dispatch by hand"}
    recent = [r for r in runs if now - _time(r["created_at"]) < timedelta(hours=24)]
    if len(recent) >= int(config["max_sessions_per_24h"]):
        return {
            "dispatch": True,
            "delay_minutes": int(config["min_gap_minutes"]) * 2,
            "reason": "daily session limit reached; next slot after a double gap",
        }
    return {"dispatch": True, "delay_minutes": int(config["min_gap_minutes"]), "reason": "ok"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True, help="JSON list of lab-session runs from the REST API")
    parser.add_argument("--current-id", type=int, default=0)
    args = parser.parse_args(argv)
    runs = json.loads(args.runs.read_text(encoding="utf-8"))
    result = decide(load_config(), runs, datetime.now(UTC), args.current_id)
    json.dump(result, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
