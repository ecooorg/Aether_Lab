"""Flow guard (0.11.0): proof that the experiment program is really producing evidence.

A green workflow run is not evidence (C5.0: 30 of 42 "successful" Aether_Reverse runs did no work). This guard looks
only at the ledger itself: during an active comparison window (``config/cycles.json``) every participant must have a
judged record (accepted or rejected, the lab's own verdict) younger than ``max_age_min``, and the window's
``compare-<cycle>.json`` must exist on ``lab-ledger``. ``lab-flowguard.yml`` runs it hourly and keeps one owner issue
open while a check fails. It reads data only and never changes the ledger.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .evidence import Ledger

JUDGED = ("accepted", "rejected")


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _complete(name: str, ledger_dir: Path | None) -> bool:
    try:
        return json.loads((ledger_dir / f"compare-{name}.json").read_text()).get("complete") is True  # type: ignore[operator]
    except (OSError, ValueError, TypeError):
        return False


def active_cycles(cycles: dict[str, Any], now: datetime, ledger_dir: Path | None = None) -> dict[str, Any]:
    """A dated cycle is active between start and end; a count-based cycle (``end_after_judged``, 2026-12-18)
    from start until its compare file on lab-ledger says it is complete."""
    active = {}
    for name, c in cycles.items():
        if _time(c["start"]) > now:
            continue
        if "end" in c and now < _time(c["end"]):
            active[name] = c
        elif "end" not in c and not _complete(name, ledger_dir):
            active[name] = c
    return active


def check(
    records: list[dict[str, Any]],
    participants: list[str],
    cycles: dict[str, Any],
    ledger_dir: Path,
    now: datetime,
    max_age_min: int = 180,
) -> list[str]:
    """Problems as text; empty when the flow is real."""
    problems: list[str] = []
    active = active_cycles(cycles, now, ledger_dir)
    if not active:
        return problems
    newest: dict[str, datetime] = {}
    for record in records:
        if record.get("verdict") in JUDGED:
            project = record["project"]["id"]
            stamp = _time(record["created_at"])
            if project not in newest or stamp > newest[project]:
                newest[project] = stamp
    for project in participants:
        if project not in newest:
            problems.append(f"{project}: no judged record in the ledger")
            continue
        age = (now - newest[project]).total_seconds() / 60
        if age > max_age_min:
            problems.append(f"{project}: newest judged record is {age:.0f} min old (limit {max_age_min})")
    for name in active:
        if not (ledger_dir / f"compare-{name}.json").exists():
            problems.append(f"cycle {name}: compare-{name}.json is missing on lab-ledger")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger-dir", type=Path, required=True, help="checkout of the lab-ledger branch")
    parser.add_argument("--projects", type=Path, required=True)
    parser.add_argument("--cycles", type=Path, required=True)
    parser.add_argument("--max-age-min", type=int, default=180)
    parser.add_argument("--out", type=Path, required=True, help="markdown report")
    args = parser.parse_args(argv)
    config = json.loads(args.projects.read_text(encoding="utf-8"))["projects"]
    participants = sorted(k for k, v in config.items() if v.get("role") == "participant")
    cycles = json.loads(args.cycles.read_text(encoding="utf-8"))
    evidence = args.ledger_dir / "evidence.jsonl"
    records = list(Ledger(evidence).records()) if evidence.exists() else []
    now = datetime.now(UTC)
    problems = check(records, participants, cycles, args.ledger_dir, now, args.max_age_min)
    active = ", ".join(active_cycles(cycles, now, args.ledger_dir)) or "none"
    lines = [
        f"Flow guard at {now:%Y-%m-%d %H:%M} UTC; active cycle: {active}; participants: {', '.join(participants)}.",
        "",
    ]
    lines += [f"- PROBLEM: {p}" for p in problems] or ["- every participant has fresh judged records"]
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
