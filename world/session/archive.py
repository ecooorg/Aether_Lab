"""Keeps the full boards in the private store ``lab/world-boards`` and proves that they can be read back.

    python -m world.session.archive add --sealed <folder> --store <folder>
    python -m world.session.archive check --store <folder> --journal <journal/sessions.jsonl> [--last 50]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from world.session import board as boards


def place(store: Path, session: int) -> Path:
    return store / f"{session // 1000:03d}" / f"{session:06d}.jsonl.gz"


def add(sealed: Path, store: Path) -> str:
    """Stores the board of a sealed session once; another board under the same number is an error."""
    row = json.loads((sealed / "genesis" / "row.json").read_text(encoding="utf-8"))
    messages = boards.fetch(sealed / "board.jsonl.gz")
    if boards.digest(messages) != row["board_sha256"]:
        raise SystemExit("the board is not the one of the journal row")
    target = place(store, row["session"])
    if target.exists():
        if boards.digest(boards.fetch(target)) != row["board_sha256"]:
            raise SystemExit(f"session {row['session']} is archived with another board")
        return "already archived"
    target.parent.mkdir(parents=True, exist_ok=True)
    boards.store(target, messages)
    return "archived"


def check(store: Path, journal: Path, last: int) -> int:
    """Reads the newest boards back and compares them with the journal; returns how many were compared."""
    rows = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()][-last:]
    for row in rows:
        path = place(store, row["session"])
        if not path.is_file() or boards.digest(boards.fetch(path)) != row["board_sha256"]:
            raise SystemExit(f"session {row['session']} cannot be read back from the archive")
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("add", "check"))
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--sealed", type=Path)
    parser.add_argument("--journal", type=Path)
    parser.add_argument("--last", type=int, default=50)
    args = parser.parse_args()
    if args.action == "add":
        print(add(args.sealed, args.store))
    else:
        print(f"{check(args.store, args.journal, args.last)} boards read back")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
