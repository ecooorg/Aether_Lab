"""Checks what a session claims and packs it for the two agent repositories. Loads no agent code.

    python -m world.session.verify --pack <folder> --bundle <folder> --result <folder> --out <folder>

Every claimed solution is run again on terms read freshly from the pack. Any difference discards the session.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

from world.checker import judge
from world.formats import check
from world.language import read
from world.language.reader import read_with
from world.pack.load import EXTRA, SHOWN, Entry, load
from world.session import board as boards
from world.session import experiments

MOST_MEMORY = 10 * 1024 * 1024
HALVES = ("genesis", "reverse")
PIECE_NAMES = frozenset({"n", "p", "q"})  # a piece may use its two inputs


class Discarded(ValueError):
    """The session cannot be trusted and must not be recorded."""


def demand(fact: bool, reason: str) -> None:
    if not fact:
        raise Discarded(reason)


def check_board(messages: list[dict], task: dict, entries: dict[str, Entry], pieces: dict) -> dict[str, int]:
    """Totals counted anew from the board; every verdict and every told term is computed again."""
    totals: Counter[str] = Counter()
    by_id: dict[str, dict] = {}
    asked: set[tuple[str, int]] = set()
    answered: set[str] = set()
    pending: dict[str, str] = {}
    guesses: set[str] = set()
    steps = 0
    for place, message in enumerate(messages, start=1):
        check(message, "board-message")
        demand(message["id"] == f"m-{place:07d}", f"message {place} has number {message['id']}")
        demand(message["session"] == task["session"], f"{message['id']} belongs to another session")
        demand(message["at_step"] >= steps, f"{message['id']} goes back in time")
        steps = message["at_step"]
        by_id[message["id"]] = message
        body, kind = message["body"], message["kind"]
        if kind == "goal":
            totals["goals"] += 1
            demand(entries[body["sequence"]].family == body["family"], f"{message['id']}: wrong family")
        elif kind == "question":
            key = body["sequence"], body["position"]
            demand(key not in asked and SHOWN <= key[1] < SHOWN + EXTRA, f"{message['id']}: question not allowed")
            asked.add(key)
            totals["questions"] += 1
        elif kind == "answer":
            demand(body["sequence"] in entries, f"{message['id']}: unknown sequence")
            if body["program"] is not None:
                demand(body["sequence"] not in answered, f"{message['id']}: second answer")
                answered.add(body["sequence"])
                pending[message["id"]] = body["sequence"]
                totals["answers"] += 1
        elif kind == "opinion" and body["trust"] == "doubtful":
            demand(message["to"] in pending, f"{message['id']}: opinion without an answer")
            guesses.add(message["to"])
        elif kind == "result":
            demand(message["to"] in pending, f"{message['id']}: result without an answer")
            sequence, answer = pending.pop(message["to"]), by_id[message["to"]]["body"]
            true = judge(read(answer["program"]), entries[sequence].terms, pieces)
            claimed = body["verdict"], body["first_wrong"], body["reason"]
            demand(claimed == (true.verdict, true.first_wrong, true.reason), f"{sequence}: {claimed} is not {true}")
            totals[{"match": "matches"}.get(true.verdict, true.verdict)] += 1
            totals["by_the_way"] += answer["by_the_way"] and true.verdict == "match"
            totals["guesses"] += message["to"] in guesses
            totals["guesses_right"] += message["to"] in guesses and true.verdict == "match"
        elif kind == "check":
            program = read_with(body["program"], experiments.LINK_NAMES)
            link = experiments.Link(body["source"], body["target"], program, body["stride"], body["offset"])
            demand(experiments.check_link(link, entries) == body["holds"], f"{message['id']}: wrong word about a link")
            totals["checks"] += 1
            totals["links"] += body["holds"]
        elif kind == "task":
            terms = experiments.pose(experiments.Task(read(body["program"]), tuple(body["first"])))
            right = body["answer"] is not None and experiments.solves(read(body["answer"]), terms, pieces)
            demand(right == body["solved"], f"{message['id']}: wrong word about an own task")
            totals["own_tasks"] += 1
            totals["own_solved"] += body["solved"]
    demand(totals["checks"] <= experiments.MOST_CHECKS, "too many checks")
    demand(totals["own_tasks"] <= experiments.MOST_TASKS, "too many own tasks")
    demand(not pending, f"{len(pending)} answers have no result")
    return {name: totals[name]
            for name in ("goals", "answers", "matches", "refuted", "failed", "questions", "by_the_way", "guesses",
                         "guesses_right", "checks", "links", "own_tasks", "own_solved")}


def check_memory(folder: Path, entries: dict[str, Entry]) -> None:
    """Only small JSON files, and only true solutions."""
    size = 0
    for path in sorted(folder.rglob("*")):
        plain = not path.is_symlink() and path.is_file() and path.suffix in (".json", ".jsonl")
        demand(plain, f"strange file {path.name}")
        size += path.stat().st_size
        text = path.read_text(encoding="utf-8")
        rows = [json.loads(text)] if path.suffix == ".json" else [json.loads(line) for line in text.splitlines()]
        if path.name == "solutions.jsonl":
            pieces = load_pieces(folder)
            for row in rows:
                demand(judge(read(row["program"]), entries[row["id"]].terms, pieces).verdict == "match",
                       f"{row['id']} is remembered with a wrong program")
    demand(size <= MOST_MEMORY, f"memory of {size} bytes is too large")


def load_pieces(folder: Path) -> dict:
    path = folder / "pieces.json"
    if not path.is_file():
        return {}
    rows = json.loads(path.read_text(encoding="utf-8"))["pieces"]
    # a piece of which only the written-out form is used needs no name of its own
    return {name: read_with(row["program"], PIECE_NAMES) for name, row in rows.items() if "program" in row}


def verify(entries: dict[str, Entry], bundle: Path, result: Path, out: Path) -> dict:
    task = json.loads((bundle / "task.json").read_text(encoding="utf-8"))
    messages = boards.fetch(result / "board.jsonl.gz")
    pieces = load_pieces(result / "genesis" / "memory")
    totals = check_board(messages, task, entries, pieces)
    rows = {half: json.loads((result / half / "row.json").read_text(encoding="utf-8")) for half in HALVES}
    for half, row in rows.items():
        check(row, "journal-row")
        demand(row["half"] == half, f"row of {row['half']} in the place of {half}")
        for name in ("session", "seed", "budget", "commits"):
            demand(row[name] == task[name], f"{half}: {name} differs from the task")
        demand(row["totals"] == totals, f"{half}: totals {row['totals']} are not {totals}")
        demand(row["board_sha256"] == boards.digest(messages), f"{half}: board differs from its fingerprint")
        demand(sum(row["steps"].values()) <= task["budget"] * 1.02, f"{half}: budget overrun")
        check_memory(result / half / "memory", entries)
    out.mkdir(parents=True)
    shutil.copy(result / "board.jsonl.gz", out / "board.jsonl.gz")
    files = {}
    for half in HALVES:
        shutil.copytree(result / half, out / half)
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        files[path.relative_to(out).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    seal = {"schema": "world-seal@1", "session": task["session"], "commits": task["commits"], "files": files}
    (out / "seal.json").write_text(json.dumps(seal, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return totals


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("pack", "bundle", "result", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    entries = load(args.pack, "practice", uses=["practice"])
    print(json.dumps({"verified": verify(entries, args.bundle, args.result, args.out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
