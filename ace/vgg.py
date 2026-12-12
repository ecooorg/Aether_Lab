"""Verified Generalization Growth (VGG) v0 for the ACE ledger (audit 5 recommendation, owner approval 2026-12-12).

Read-only over a checkout of the ``ace-ledger`` branch (``entries/*.json``). Per ledger entry, in sequence order: tasks learned,
how many of them reuse a stored skill (the program calls ``@skill``), and search cost (candidates per learned task). Totals:
skills learned, share learned by reuse. A measurement for the owner, never a gate and never evidence for production.

Usage: python -m ace.vgg --ledger-dir <checkout of ace-ledger>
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    print(json.dumps(report(load_entries(args.ledger_dir)), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
