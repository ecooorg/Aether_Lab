"""Takes a half's own challenger and writes the promise of its comparison (development plan, step 05.3).

The half says what it changed and how likely it thinks a win (``challenger/PROPOSAL.json``). Everything that decides the
outcome is chosen here: the set, the seeds, the budget and the length. The final test is never used. No agent code is
loaded or run; nothing is pushed or started.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from world.formats import BOARD_VERSION, check
from world.language import LANGUAGE_VERSION

HALVES = ("genesis", "reverse")
SEEDS, BUDGET, SESSIONS = [1, 2, 3, 4, 5], 10**9, 10
PACK = "2"  # a proposal is judged on the encyclopedia
MOST_A_WEEK = 2
MOST_BYTES = 20 * 1024 * 1024
NOT_FOR_THE_HALF = ("tests", "memory")  # what a challenger may neither bring nor change


class Refused(ValueError):
    """The proposal does not become a comparison; the message says why."""


def files_of(folder: Path) -> dict[str, bytes]:
    found = {}
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        if "__pycache__" in relative.parts or relative.name in (".gitkeep", "PROPOSAL.json"):
            continue
        if path.is_symlink():
            raise Refused(f"{relative} is a link")
        if path.is_file():
            found[relative.as_posix()] = path.read_bytes()
    return found


def changed(champion: Mapping[str, bytes], challenger: Mapping[str, bytes]) -> list[str]:
    """Code and data files that differ; the version note does not count."""
    brought = [name for name in challenger if name.split("/")[0] in NOT_FOR_THE_HALF]
    if brought:
        raise Refused(f"a challenger may not bring {brought[0]}")
    names = {name for name in (*champion, *challenger) if name.split("/")[0] not in NOT_FOR_THE_HALF}
    return sorted(name for name in names - {"VERSION.json"} if champion.get(name) != challenger.get(name))


def proposal_of(half: Path) -> dict[str, Any]:
    path = half / "challenger" / "PROPOSAL.json"
    if not path.is_file():
        raise Refused("there is no proposal")
    proposal = json.loads(path.read_text(encoding="utf-8"))
    check(proposal, "proposal")
    champion, challenger = files_of(half / "champion"), files_of(half / "challenger")
    if not changed(champion, challenger):
        raise Refused("the challenger changes nothing")
    if sum(map(len, challenger.values())) > MOST_BYTES:
        raise Refused("the challenger is too large")
    version = json.loads(challenger.get("VERSION.json", b"{}"))
    if version.get("language") != LANGUAGE_VERSION or version.get("board") != BOARD_VERSION:
        raise Refused("the challenger is made for another version of the world")
    return proposal


def number_after(journals: Sequence[Path]) -> str:
    used = [int(m.group(1)) for folder in journals for p in folder.glob("cmp-*.json")
            if (m := re.fullmatch(r"cmp-(\d{4})", p.stem))]
    return f"cmp-{max(used, default=0) + 1:04d}"


def promise(
    proposal: Mapping[str, Any], records: Sequence[Mapping[str, Any]], name: str, *, champion: str, challenger: str,
    other_half: str, lab: str, lately: int,
) -> dict[str, Any]:
    """The record to commit before the run. ``records`` are the half's comparisons, ``lately`` the number of its own
    proposals taken in the last seven days."""
    if any(record["verdict"] is None for record in records):
        raise Refused("another comparison is still open")
    if lately >= MOST_A_WEEK:
        raise Refused(f"no more than {MOST_A_WEEK} proposals a week")
    if any(record["challenger"] == challenger for record in records):
        raise Refused("this version was compared already")
    own = sum(record["source"] == "own" for record in records)
    made = {
        "schema": "world-comparison@1", "id": name, "question": proposal["question"], "change": proposal["change"],
        "source": "own", "champion": champion, "challenger": challenger, "other_half": other_half, "lab": lab,
        "world": {"pack": PACK, "language": LANGUAGE_VERSION, "board": BOARD_VERSION},
        "measure": proposal["measure"], "threshold": "Protocol, sections 4 to 6",
        "set": ("tuning-a", "tuning-c")[own % 2],  # tuning B is kept for confirmations
        "seeds": SEEDS, "budget": BUDGET, "sessions": SESSIONS, "pairs": [], "confirmation": None, "verdict": None,
        "lesson": "",
    }
    check(made, "comparison")
    return made


def commit_of(repository: Path, *paths: str) -> str:
    found = subprocess.check_output(["git", "-C", str(repository), "log", "-1", "--format=%H", "--", *paths], text=True)
    return found.strip()


def lately_taken(repository: Path, records: Mapping[Path, Mapping[str, Any]]) -> int:
    """Own proposals whose record entered the journal within the last seven days."""
    count = 0
    for path, record in records.items():
        if record["source"] == "own":
            added = subprocess.check_output(
                ["git", "-C", str(repository), "log", "--since=7 days ago", "--diff-filter=A", "--format=%H", "--",
                 path.relative_to(repository).as_posix()], text=True)
            count += bool(added.strip())
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--half", required=True, choices=HALVES)
    parser.add_argument("--genesis", required=True, type=Path)
    parser.add_argument("--reverse", required=True, type=Path)
    parser.add_argument("--lab", default=".", type=Path)
    args = parser.parse_args()
    folders = {"genesis": args.genesis.resolve(), "reverse": args.reverse.resolve()}
    half = folders[args.half]
    other = folders[HALVES[1 - HALVES.index(args.half)]]
    try:
        proposal = proposal_of(half)
        records = {path: json.loads(path.read_text(encoding="utf-8")) for path in half.glob("journal/cmp-*.json")}
        name = number_after([folder / "journal" for folder in folders.values()])
        record = promise(
            proposal, list(records.values()), name, champion=commit_of(half, "champion"),
            challenger=commit_of(half, "challenger"), other_half=commit_of(other, "champion"),
            lab=commit_of(args.lab), lately=lately_taken(half, records))
    except (Refused, ValueError) as error:
        raise SystemExit(f"refused: {error}") from None
    (half / "journal" / f"{name}.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(name)


if __name__ == "__main__":
    main()
