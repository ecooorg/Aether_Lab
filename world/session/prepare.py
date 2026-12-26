"""Prepares one session: checks the judge, reads the pack and writes the bundle that the run may see.

    python -m world.session.prepare --pack <folder> --planted <folder> --genesis <repo> --reverse <repo> \
        --lab-commit <sha> --budget <steps> --goals <n> --questions <n> --out <bundle>

This job may read private data and loads no agent code.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from world.checker import planted
from world.pack.load import Entry, load

PACK_VERSION = "2"
PLANTED_VERSION = "1"  # the planted cases are sequences of pack 1, all of them in the practice part of pack 2 too


def commit(repository: Path) -> str:
    return subprocess.check_output(["git", "-C", str(repository), "rev-parse", "HEAD"], text=True).strip()


def last_session(repository: Path) -> int:
    """Number of the last session recorded in a half's journal; 0 when there is none."""
    path = repository / "journal" / "sessions.jsonl"
    if not path.is_file():
        return 0
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return json.loads(lines[-1])["session"] if lines else 0


def next_session(genesis: Path, reverse: Path) -> int:
    ours, theirs = last_session(genesis), last_session(reverse)
    if ours != theirs:
        raise SystemExit(f"the halves differ: Genesis recorded {ours}, Reverse {theirs}; repeat the missing record")
    return ours + 1


def check_judge(pack: Path, cases: Path) -> dict[str, Entry]:
    """The practice entries, after the judge passed every planted case."""
    entries = load(pack, "practice", PACK_VERSION)
    bad = planted.failures(planted.frozen(cases, PLANTED_VERSION), entries)
    if bad:
        raise SystemExit("the judge failed planted cases: " + "; ".join(bad[:3]))
    return entries


def bundle(out: Path, task: dict, entries: list[Entry], notice: bytes) -> None:
    out.mkdir(parents=True)
    (out / "task.json").write_text(json.dumps(task, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    (out / "NOTICE.txt").write_bytes(notice)
    with (out / "entries.jsonl").open("w", encoding="utf-8") as file:
        for entry in entries:
            row = {"id": entry.id, "use": entry.use, "family": entry.family, "terms": entry.terms}
            file.write(json.dumps(row, separators=(",", ":")) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("pack", "planted", "genesis", "reverse", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--lab-commit", required=True)
    for name in ("budget", "goals", "questions"):
        parser.add_argument(f"--{name}", type=int, required=True)
    parser.add_argument("--note", default="")
    args = parser.parse_args()
    entries = check_judge(args.pack, args.planted)
    number = next_session(args.genesis, args.reverse)
    task = {
        "session": number,
        "seed": number,
        "budget": args.budget,
        "goals": args.goals,
        "questions": args.questions,
        "pack": PACK_VERSION,
        "commits": {"genesis": commit(args.genesis), "reverse": commit(args.reverse), "lab": args.lab_commit},
        "note": args.note,
    }
    practice = [entry for entry in entries.values() if entry.use == "practice"]
    bundle(args.out, task, practice, (args.pack / "NOTICE.txt").read_bytes())
    print(json.dumps(task))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
