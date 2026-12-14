"""Verified Generalization Growth (VGG) v0 for the ACE ledger (audit 5 recommendation, owner approval 2026-12-12).

Read-only over a checkout of the ``ace-ledger`` branch (``entries/*.json``). Per ledger entry, in sequence order: tasks learned,
how many of them reuse a stored skill (the program calls ``@skill``), and search cost (candidates per learned task). Totals:
skills learned, share learned by reuse. A measurement for the owner, never a gate and never evidence for production.

Manual interventions (specification "Evolutionary Autonomous Improvement", section 6): with ``--runs-json`` (saved pages of
the GitHub API ``/actions/runs`` response) the report also counts, per UTC day and per workflow, the runs a person started
(``triggering_actor.type == "User"``). A falling count means the chain needs fewer restarts and stops by hand.

Usage: python -m ace.vgg --ledger-dir <checkout of ace-ledger> [--runs-json runs.json ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

SCHEMA = "ace-vgg@0"


def load_entries(ledger_dir: Path) -> list[dict[str, Any]]:
    entries = []
    for path in sorted((ledger_dir / "entries").glob("*.json")):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        payload = item.get("payload") if isinstance(item, dict) else None
        if isinstance(payload, dict) and isinstance(payload.get("actions"), list):
            entries.append({"file": path.name, "actions": [a for a in payload["actions"] if isinstance(a, dict)]})
    return entries


def report(entries: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    learned_total = reused_total = 0
    for entry in entries:
        wins = [a for a in entry["actions"] if a.get("success")]
        reused = sum(1 for a in wins if "@" in str(a.get("program") or ""))
        cost = sum(int(a.get("candidates") or 0) for a in entry["actions"])
        rows.append({"entry": entry["file"], "learned": len(wins), "reused": reused,
                     "candidates_per_learned": round(cost / len(wins)) if wins else None})
        learned_total += len(wins)
        reused_total += reused
    return {"schema": SCHEMA, "entries": len(rows), "learned": learned_total, "learned_by_reuse": reused_total,
            "reuse_share": round(reused_total / learned_total, 4) if learned_total else None, "by_entry": rows,
            "mode": "measurement"}


def manual_interventions(pages: list[Any]) -> dict[str, Any]:
    """Runs started by a person, per UTC day and per workflow name. Duplicate run ids across pages count once."""
    seen: set[Any] = set()
    per_day: dict[str, int] = {}
    per_workflow: dict[str, int] = {}
    for page in pages:
        runs = page.get("workflow_runs", []) if isinstance(page, dict) else []
        for run in runs:
            if not isinstance(run, dict) or run.get("id") in seen:
                continue
            seen.add(run.get("id"))
            actor = run.get("triggering_actor") or run.get("actor") or {}
            if not isinstance(actor, dict) or actor.get("type") != "User":
                continue
            day = str(run.get("created_at", ""))[:10]
            per_day[day] = per_day.get(day, 0) + 1
            name = str(run.get("name") or run.get("path") or "?")
            per_workflow[name] = per_workflow.get(name, 0) + 1
    return {"runs_seen": len(seen), "manual_runs": sum(per_day.values()), "manual_per_day": dict(sorted(per_day.items())),
            "manual_per_workflow": dict(sorted(per_workflow.items()))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger-dir", type=Path, required=True)
    parser.add_argument("--runs-json", type=Path, nargs="*", default=[])
    args = parser.parse_args(argv)
    result = report(load_entries(args.ledger_dir))
    if args.runs_json:
        result["interventions"] = manual_interventions([json.loads(p.read_text(encoding="utf-8")) for p in args.runs_json])
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
