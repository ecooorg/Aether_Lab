"""The common bench of the tournament: one life, one exam and one report for every participant.

A life has four parts of equal length. Every part is a new process that gets nothing but the memory folder, so only
what was written down counts. After every part, and once with empty memory, the participant sits the same exam.

The parent process alone knows the hidden terms. A participant gets 12 terms of a sequence, may ask for up to three
more, and is told right or wrong only for practice. Time is processor time, corrected for the speed of the machine.

    python -m tournament.bench --worlds <folder of packs> --world sequences --participant listing --seed 1 --life 900
"""

from __future__ import annotations

import argparse
import collections
import importlib
import json
import math
import multiprocessing as mp
import os
import random
import resource
import shutil
import tempfile
import traceback
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tournament import lang3

SHOWN, QUESTIONS, TRIES = 12, 3, 2
PARTS = 4
MOST_MEMORY = 20 * 2**20
MOST_IDEAS = 200
WORLDS = {"sequences": "2", "blocks": "4"}
REFERENCE_SPEED = 0.6  # processor seconds of ``calibrate`` that count as one machine of normal speed


@dataclass(frozen=True)
class Task:
    id: str
    terms: tuple[int, ...]  # the first 12


@dataclass(frozen=True)
class Row:
    id: str
    family: str
    terms: tuple[int, ...]


# ---- time ------------------------------------------------------------------------------------------------------------
def processor() -> float:
    own, children = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return own.ru_utime + own.ru_stime + children.ru_utime + children.ru_stime


def calibrate() -> float:
    """How slow this machine is: 1 is normal, 2 takes twice as long for the same work."""
    lang3.library()  # building it is not part of the measurement
    best = math.inf
    for _ in range(3):
        start = processor()
        lang3.Listing(120_000, 10**8)
        sum(k * k % 7 for k in range(1_500_000))
        best = min(best, processor() - start)
    return best / REFERENCE_SPEED


class Clock:
    def __init__(self, seconds: float, slowness: float) -> None:
        self.seconds, self._slowness, self._start = seconds, slowness, processor()

    @property
    def used(self) -> float:
        return (processor() - self._start) / self._slowness

    @property
    def left(self) -> float:
        return self.seconds - self.used


# ---- the world as a participant sees it ------------------------------------------------------------------------------
class World:
    """The only way to the hidden terms: questions and answers through a pipe."""

    def __init__(self, tasks: Sequence[Task], pipe: Any) -> None:
        self.tasks, self._pipe = tuple(tasks), pipe

    def ask(self, task: str, place: int) -> int | None:
        """Term 12, 13 or 14; None when it does not exist or may not be told."""
        self._pipe.send(("ask", task, place))
        return self._pipe.recv()

    def answer(self, task: str, program: str) -> str:
        """``right``, ``wrong``, or ``closed`` after two answers and in an exam."""
        self._pipe.send(("answer", task, program))
        return self._pipe.recv()


def fits(program: str, row: Row) -> bool:
    return lang3.valid(program) and lang3.agrees(program, row.terms) == len(row.terms)


class Desk:
    """The parent's side: keeps the hidden terms, counts questions and answers."""

    def __init__(self, rows: Iterable[Row], exam: bool) -> None:
        self._rows, self._exam = {row.id: row for row in rows}, exam
        self.asked: dict[str, set[int]] = collections.defaultdict(set)
        self.tries: collections.Counter[str] = collections.Counter()
        self.right: set[str] = set()
        self.refused = 0

    def reply(self, message: Any) -> Any:
        try:
            kind, name, what = message
            row = self._rows[name]
            if kind == "ask" and type(what) is int and SHOWN <= what < SHOWN + QUESTIONS and what < len(row.terms):
                self.asked[name].add(what)
                return row.terms[what]
            if kind == "answer" and not self._exam and self.tries[name] < TRIES and isinstance(what, str):
                self.tries[name] += 1
                if fits(what, row):
                    self.right.add(name)
                    return "right"
                return "wrong"
        except (KeyError, TypeError, ValueError):
            pass
        self.refused += 1
        return None if isinstance(message, tuple) and message and message[0] == "ask" else "closed"


# ---- running one participant in a process of its own -----------------------------------------------------------------
def _child(pipe: Any, place: str, memory: str | None, out: str | None, tasks: Sequence[Task], seconds: float,
           slowness: float, seed: int, without: bool) -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (int(seconds * slowness * 1.3) + 20,) * 2)
    resource.setrlimit(resource.RLIMIT_AS, (6 * 2**30,) * 2)
    try:
        random.seed(seed)
        module, _, name = place.partition(":")
        made = getattr(importlib.import_module(module), name or "Participant")(
            memory=Path(memory) if memory else None, seed=seed, without=without)
        clock, world = Clock(seconds, slowness), World(tasks, pipe)
        if out is not None:
            made.live(world, clock)
            used = clock.used
            made.save(Path(out))
            pipe.send(("done", used, [str(idea) for idea in made.ideas()][:MOST_IDEAS]))
        else:
            answers = made.solve(world, clock)
            pipe.send(("done", clock.used, answers))
    except BaseException:  # the parent has to hear of every failure
        pipe.send(("failed", traceback.format_exc(limit=6)))


def run(place: str, rows: Sequence[Row], *, exam: bool, memory: Path | None, out: Path | None, seconds: float,
        slowness: float, seed: int, without: bool = False) -> tuple[Desk, dict[str, Any]]:
    desk = Desk(rows, exam)
    tasks = [Task(row.id, row.terms[:SHOWN]) for row in rows]
    here, there = mp.Pipe()
    child = mp.get_context("spawn").Process(
        target=_child, args=(there, place, memory and str(memory), out and str(out), tasks, seconds, slowness, seed,
                             without))
    child.start()
    there.close()
    try:
        while True:
            message = here.recv()
            if message[0] in ("done", "failed"):
                break
            here.send(desk.reply(message))
    except (EOFError, BrokenPipeError):
        message = ("failed", "the process ended without a word: over its time or memory")
    child.join()
    if message[0] == "failed":
        return desk, {"failed": message[1]}
    return desk, {"used": message[1], "made": message[2], "over": message[1] > seconds * 1.05}


# ---- marks -----------------------------------------------------------------------------------------------------------
def mark(answers: Any, rows: Sequence[Row]) -> dict[str, Any]:
    """An answer is ``(program, sure)``. Only sure answers count, right or false."""
    right, false, families = [], 0, collections.Counter()
    for row in rows:
        made = answers.get(row.id) if isinstance(answers, dict) else None
        if not made or not made[1]:
            continue
        if fits(made[0], row):
            right.append(row.id)
            families[row.family] += 1
        else:
            false += 1
    return {"right": len(right), "false": false, "families": len(families), "solved": right}


def twin_ideas(ideas: Sequence[str], seed: int) -> list[str]:
    """As many programs with the same lengths from a plain letter statistic of the ideas: what habit alone gives."""
    rng, after = random.Random(f"twin:{seed}"), collections.defaultdict(list)
    for idea in ideas:
        for a, b in zip("^" + idea, idea, strict=False):
            after[a].append(b)
    made = []
    for idea in ideas:
        for _ in range(3000):
            text = ""
            while len(text) < len(idea):
                text += rng.choice(after.get(text[-1:] or "^") or list(lang3.LETTERS))
            if lang3.valid(text) and text not in ideas:
                made.append(text)
                break
    return made


def met(ideas: Iterable[str], closed: dict[tuple[int, ...], list[Row]], known: set[tuple[int, ...]]) -> int:
    """How many different ideas turn up as sequences of the closed part that practice never showed."""
    seen = set()
    for idea in ideas:
        if not lang3.valid(idea):
            continue
        start = tuple(lang3.values(idea, SHOWN, 20_000))
        if start not in known and any(fits(idea, row) for row in closed.get(start, ())):
            seen.add(start)
    return len(seen)


# ---- one whole run ---------------------------------------------------------------------------------------------------
def worlds(folder: Path, name: str) -> tuple[list[Row], list[Row]]:
    """Practice and exam. The exam of round 1 is a set that earlier work has read; round 3 uses an unopened one."""
    lines = (folder / WORLDS[name] / "practice.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    practice = sorted((r for r in rows if r["use"] == "practice"), key=lambda r: r["id"])
    if name == "sequences":  # the development probe of phase 3, so that numbers can be compared with the champion
        random.Random(20261227).shuffle(practice)
        exam, practice = practice[:2000], practice[2000:]
    else:
        exam = [r for r in rows if r["use"] == "probe"]

    def pick(part: Iterable[dict[str, Any]]) -> list[Row]:
        return [Row(r["id"], r["family"], tuple(r["terms"])) for r in sorted(part, key=lambda r: r["id"])]

    return pick(practice), pick(exam)


def whole(place: str, practice: Sequence[Row], exam: Sequence[Row], *, seed: int, life: float, sitting: float,
          without: bool = False, say: Callable[[str], None] = lambda text: None) -> dict[str, Any]:
    slowness = calibrate()
    report: dict[str, Any] = {
        "participant": place.rsplit(".", 1)[-1], "seed": seed, "life": life, "sitting": sitting, "without": without,
        "slowness": round(slowness, 3), "exams": [], "parts": [], "failed": None}
    work = Path(tempfile.mkdtemp(prefix="aether-life-"))
    settings = {"slowness": slowness, "without": without}

    def sit(memory: Path | None, part: int) -> None:
        copy = None
        if memory is not None:
            copy = work / f"exam-{part}"
            shutil.copytree(memory, copy)
        desk, end = run(place, exam, exam=True, memory=copy, out=None, seconds=sitting, seed=seed, **settings)
        if "failed" in end:
            report["failed"] = f"exam {part}: {end['failed']}"
            return
        marks = mark(end["made"], exam)
        report["exams"].append({"part": part, **marks, "used": round(end["used"], 1), "over": end["over"],
                                "questions": sum(map(len, desk.asked.values())), "refused": desk.refused})
        say(f"exam {part}: right {marks['right']} false {marks['false']}")

    try:
        sit(None, 0)
        memory, ideas, tried = None, [], set()
        for part in range(1, PARTS + 1):
            if report["failed"]:
                break
            order = [row for row in practice if row.id not in tried]
            random.Random(f"order:{seed}:{part}").shuffle(order)
            out = work / f"memory-{part}"
            out.mkdir()
            desk, end = run(place, order, exam=False, memory=memory, out=out, seconds=life / PARTS,
                            seed=1000 * seed + part, **settings)
            size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
            if "failed" in end or size > MOST_MEMORY:
                report["failed"] = f"part {part}: {end.get('failed') or 'memory over 20 MiB'}"
                break
            tried |= set(desk.tries)
            ideas = end["made"]
            report["parts"].append({
                "part": part, "right": len(desk.right), "answers": sum(desk.tries.values()), "memory": size,
                "used": round(end["used"], 1), "over": end["over"], "refused": desk.refused})
            memory = out
            sit(memory, part)
        closed: dict[tuple[int, ...], list[Row]] = collections.defaultdict(list)
        for row in exam:
            closed[row.terms[:SHOWN]].append(row)
        known = {row.terms[:SHOWN] for row in practice}
        report["ideas"] = {"given": len(ideas), "met": met(ideas, closed, known),
                           "met_by_habit": met(twin_ideas(ideas, seed), closed, known)}
        report["measures"] = measures(report)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return report


def measures(report: dict[str, Any]) -> dict[str, Any]:
    if report["failed"] or len(report["exams"]) != PARTS + 1:
        return {}
    right = [e["right"] for e in report["exams"]]
    last, half = report["exams"][-1], PARTS // 2
    first_half, second_half = right[half] - right[0], right[-1] - right[half]
    claimed = last["right"] + last["false"]
    return {
        "right": right[-1], "false_share": round(last["false"] / claimed, 3) if claimed else 0.0,
        "value_of_memory": right[-1] - right[0], "gain_first_half": first_half, "gain_second_half": second_half,
        "new_solutions": len(set(last["solved"]) - set(report["exams"][0]["solved"])),
        "ideas_over_habit": report["ideas"]["met"] - report["ideas"]["met_by_habit"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--worlds", type=Path, required=True)
    parser.add_argument("--world", choices=sorted(WORLDS), required=True)
    parser.add_argument("--participant", required=True)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--life", type=float, default=900)
    parser.add_argument("--sitting", type=float, default=60)
    parser.add_argument("--without", action="store_true", help="switch the participant's main mechanism off")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    practice, exam = worlds(args.worlds, args.world)
    report = {"world": args.world, **whole(
        f"tournament.participants.{args.participant}", practice, exam, seed=args.seed, life=args.life,
        sitting=args.sitting, without=args.without, say=lambda text: print(text, flush=True))}
    if args.out:
        args.out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    short = ("world", "participant", "seed", "without", "failed", "measures", "ideas")
    print(json.dumps({k: report[k] for k in short if k in report}))
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
