"""The common bench of the tournament: one life, one exam and one report for every participant.

A life has four parts of equal length. Every part is a new process that gets nothing but the memory folder, so only
what was written down counts. After every part, and once with empty memory, the participant sits the same exam.

The parent process alone knows the hidden terms. A participant gets 12 terms of a sequence, may ask for up to three
more, and is told right or wrong only for practice. Time is processor time, corrected for the speed of the machine.

    python -m tournament.bench run --worlds <folder of packs> --world sequences --participant chance --seed 1 --out
    <file>

On GitHub the same is done in three jobs: ``prepare`` leaves out what the exam hides, ``live`` runs one life without
the hidden terms, ``judge`` marks all answers.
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
# prototypes of the big base, allowed more by the Owner on 2026-12-29; named here, so that no participant can grant it
ROOM = {"granary3": 100 * 2**20, "granary5": 100 * 2**20}


def room(place: str) -> int:
    """The most bytes of memory the participant at this place may keep."""
    return ROOM.get((place.partition(":")[2] or place.rsplit(".", 1)[-1]).lower(), MOST_MEMORY)


MOST_IDEAS = 200
WORLDS = {"sequences": "2", "blocks": "4", "devices": None}
ARMS = {"full": {}, "without": {"without": True}, "chance": {"choice": "chance"}}
PROBES = 16  # for one device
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

    def fits(self, program: str) -> bool:
        return lang3.valid(program) and lang3.agrees(program, self.terms) == len(self.terms)


@dataclass(frozen=True)
class Device:
    """A closed box with two inputs and one output, put together from hidden parts that other devices have too."""

    id: str
    family: str
    program: str
    terms: tuple[int, ...] = ()

    def fits(self, program: str) -> bool:
        rng = random.Random(self.id)
        places = [(rng.randint(0, 60), rng.randint(0, 60)) for _ in range(300)]
        return lang3.valid(program) and lang3.at(program, places) == lang3.at(self.program, places)


def devices(practice: int = 4000, exam: int = 300, parts: int = 40, seed: str = "devices:1") -> tuple[list, list]:
    """The world of the experimenter: every device is part i of (part j, part k) or of (part j, second input)."""
    rng, places = random.Random(seed), [(x, y) for x in range(0, 40, 3) for y in range(0, 40, 4)]
    seen: set[tuple] = set()

    def expression(size: int) -> str:
        if size == 1:
            return rng.choice("KKLLBC")
        left = rng.randrange(1, size - 1, 2)
        return expression(left) + expression(size - 1 - left) + rng.choice("DDEEFFGH")

    def new(text: str) -> bool:
        values = tuple(lang3.at(text, places))
        if values.count(None) > len(places) // 8 or len(set(values)) < 8 or values in seen:
            return False
        seen.add(values)
        return True

    kinds: list[str] = []
    while len(kinds) < parts:
        text = expression(rng.choice((3, 3, 5, 5, 7)))
        if "K" in text and "L" in text and new(text):
            kinds.append(text)
    made: list[Device] = []
    while len(made) < practice + exam:
        i, j, k = (rng.randrange(parts) for _ in range(3))
        second = kinds[k] if rng.random() < 0.6 else "L"
        text = "".join(kinds[j] if c == "K" else second if c == "L" else c for c in kinds[i])
        if new(text):
            made.append(Device(f"d{len(made):05}", f"part{i:02}", text))
    return made[:practice], made[practice:]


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

    def probe(self, task: str, x: int, y: int) -> int | None:
        """Only for devices: the output for the inputs x and y, each from 0 to 60; None when it fails or is refused."""
        self._pipe.send(("probe", task, (x, y)))
        return self._pipe.recv()

    def answer(self, task: str, program: str) -> str:
        """``right``, ``wrong``, or ``closed`` after two answers and in an exam."""
        self._pipe.send(("answer", task, program))
        return self._pipe.recv()


def fits(program: str, row: Row | Device) -> bool:
    return row.fits(program)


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
            if kind == "probe" and isinstance(row, Device) and len(self.asked[name]) < PROBES:
                x, y = what
                if type(x) is int and type(y) is int and 0 <= x <= 60 and 0 <= y <= 60:
                    self.asked[name].add(what)
                    return lang3.at(row.program, [what])[0]
            if kind == "answer" and not self._exam and self.tries[name] < TRIES and isinstance(what, str):
                self.tries[name] += 1
                if fits(what, row):
                    self.right.add(name)
                    return "right"
                return "wrong"
        except (KeyError, TypeError, ValueError):
            pass
        self.refused += 1
        return None if isinstance(message, tuple) and message and message[0] in ("ask", "probe") else "closed"


def foresee(made: Any, tasks: Sequence[Task]) -> dict[str, float]:
    """What a participant that offers ``forecast`` believes it can solve: task -> a number, higher means sooner."""
    if not hasattr(made, "forecast"):
        return {}
    try:
        return {str(k): float(v) for k, v in made.forecast(tuple(tasks)).items() if math.isfinite(float(v))}
    except Exception:  # a forecast that fails leaves the exam as it is
        return {}


# ---- running one participant in a process of its own -----------------------------------------------------------------
def _child(
    pipe: Any,
    place: str,
    memory: str | None,
    out: str | None,
    tasks: Sequence[Task],
    seconds: float,
    slowness: float,
    seed: int,
    arm: str,
) -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (int(seconds * slowness * 1.3) + 20,) * 2)
    resource.setrlimit(resource.RLIMIT_AS, (6 * 2**30,) * 2)
    try:
        random.seed(seed)
        module, _, name = place.partition(":")
        made = getattr(importlib.import_module(module), name or "Participant")(
            memory=Path(memory) if memory else None, seed=seed, **ARMS[arm]
        )
        clock, world = Clock(seconds, slowness), World(tasks, pipe)
        if out is not None:
            made.live(world, clock)
            used = clock.used
            made.save(Path(out))
            note = made.note() if hasattr(made, "note") else {}
            pipe.send(("done", used, [str(idea) for idea in made.ideas()][:MOST_IDEAS], note))
        else:
            foreseen = foresee(made, tasks)  # said before any sequence is tried
            answers = made.solve(world, clock)
            pipe.send(("done", clock.used, answers, foreseen))
    except BaseException:  # the parent has to hear of every failure
        pipe.send(("failed", traceback.format_exc(limit=6)))


def run(
    place: str,
    rows: Sequence[Row],
    *,
    exam: bool,
    memory: Path | None,
    out: Path | None,
    seconds: float,
    slowness: float,
    seed: int,
    arm: str = "full",
) -> tuple[Desk, dict[str, Any]]:
    desk = Desk(rows, exam)
    tasks = [Task(row.id, row.terms[:SHOWN]) for row in rows]
    here, there = mp.Pipe()
    child = mp.get_context("spawn").Process(
        target=_child,
        args=(there, place, memory and str(memory), out and str(out), tasks, seconds, slowness, seed, arm),
    )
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
    extra = message[3] if len(message) > 3 else {}
    return desk, {
        "used": message[1],
        "made": message[2],
        "over": message[1] > seconds * 1.05,
        "foreseen": extra if exam else {},
        "note": {} if exam else extra,
    }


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


def told(terms: Sequence[int]) -> float:
    """Bits the shown terms carry, by the simplest of themselves and their first two differences."""
    rows, best = list(terms[:SHOWN]), math.inf
    for k in range(3):
        best = min(best, sum(math.log2(1 + abs(x)) for x in rows) + 4 * k)
        rows = [b - a for a, b in zip(rows, rows[1:], strict=False)]
    return best


def ranking(score: Sequence[float], hit: Sequence[bool]) -> float | None:
    """How likely a solved sequence stands above an unsolved one: 0.5 is a coin, 1 is never wrong."""
    order = sorted(range(len(score)), key=score.__getitem__)
    total, start, solved = 0.0, 0, sum(hit)
    if not 0 < solved < len(hit):
        return None
    while start < len(order):
        end = start
        while end + 1 < len(order) and score[order[end + 1]] == score[order[start]]:
            end += 1
        total += sum(hit[order[k]] for k in range(start, end + 1)) * ((start + end) / 2 + 1)
        start = end + 1
    return round((total - solved * (solved + 1) / 2) / (solved * (len(hit) - solved)), 4)


def knows(answers: Any, foreseen: dict[str, float], rows: Sequence[Row]) -> dict[str, Any]:
    """The forecast against what was solved, claimed or not, beside what simplicity alone would have said."""
    made = answers if isinstance(answers, dict) else {}
    hit = [bool(made.get(row.id)) and fits(made[row.id][0], row) for row in rows]
    return {
        "forecast": ranking([foreseen.get(row.id, 0.0) for row in rows], hit),
        "simplicity": ranking([-told(row.terms) for row in rows], hit),
        "solved": sum(hit),
    }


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
def worlds(folder: Path, name: str) -> tuple[list, list]:
    """Practice and exam. The exam of round 1 is a set that earlier work has read; round 3 uses an unopened one."""
    if name == "devices":
        return devices()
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


def life(
    place: str,
    practice: Sequence,
    exam: Sequence,
    *,
    seed: int,
    life: float,
    sitting: float,
    arm: str = "full",
    say: Callable[[str], None] = lambda text: None,
    start: Path | None = None,
    keep: Path | None = None,
    link: int = 0,
) -> dict[str, Any]:
    """One life with its exams. The answers stay unmarked, so the exam rows may lack what the exam hides."""
    slowness = calibrate()
    report: dict[str, Any] = {
        "participant": place.rsplit(".", 1)[-1],
        "seed": seed,
        "life": life,
        "sitting": sitting,
        "arm": arm,
        "slowness": round(slowness, 3),
        "exams": [],
        "parts": [],
        "ideas": [],
        "failed": None,
    }
    work = Path(tempfile.mkdtemp(prefix="aether-life-"))
    settings = {"slowness": slowness, "arm": arm}

    def sit(memory: Path | None, part: int) -> None:
        copy = None
        if memory is not None:
            copy = work / f"exam-{part}"
            shutil.copytree(memory, copy)
        desk, end = run(place, exam, exam=True, memory=copy, out=None, seconds=sitting, seed=seed, **settings)
        if "failed" in end:
            report["failed"] = f"exam {part}: {end['failed']}"
            return
        report["exams"].append(
            {
                "part": part,
                "answers": end["made"],
                **({"foreseen": end["foreseen"]} if end["foreseen"] else {}),
                "used": round(end["used"], 1),
                "over": end["over"],
                "questions": sum(map(len, desk.asked.values())),
                "refused": desk.refused,
            }
        )
        say(f"exam {part}: {len(end['made']) if isinstance(end['made'], dict) else 0} answers, {end['used']:.0f} s")

    # a link of a relay goes on from the memory of the link before it, with other chances than that one had
    turn = f":{link}" if link else ""
    try:
        sit(start, 0)
        memory, tried = start, set()
        for part in range(1, PARTS + 1):
            if report["failed"]:
                break
            order = [row for row in practice if row.id not in tried]
            random.Random(f"order:{seed}:{part}{turn}").shuffle(order)
            out = work / f"memory-{part}"
            out.mkdir()
            desk, end = run(
                place,
                order,
                exam=False,
                memory=memory,
                out=out,
                seconds=life / PARTS,
                seed=1000 * seed + part + 1_000_000 * link,
                **settings,
            )
            size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
            if "failed" in end or size > room(place):
                report["failed"] = f"part {part}: {end.get('failed') or f'memory over {room(place) >> 20} MiB'}"
                break
            tried |= set(desk.tries)
            report["ideas"] = end["made"]
            report["parts"].append(
                {
                    "part": part,
                    "right": len(desk.right),
                    "answers": sum(desk.tries.values()),
                    "memory": size,
                    "used": round(end["used"], 1),
                    "over": end["over"],
                    "refused": desk.refused,
                    **({"note": end["note"]} if end["note"] else {}),
                }
            )

            say(
                f"part {part}: right {len(desk.right)} of {sum(desk.tries.values())}, {size} bytes, {end['used']:.0f} s"
            )
            memory = out
            sit(memory, part)
        if keep is not None and memory is not None and not report["failed"]:
            shutil.copytree(memory, keep, dirs_exist_ok=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return report


def judge(report: dict[str, Any], practice: Sequence, exam: Sequence) -> dict[str, Any]:
    """Marks every exam of a life with all known terms."""
    made = {
        **report,
        "exams": [
            {
                **{k: v for k, v in e.items() if k not in ("answers", "foreseen")},
                **mark(e["answers"], exam),
                **({"knows": knows(e["answers"], e["foreseen"], exam)} if "foreseen" in e else {}),
            }
            for e in report["exams"]
        ],
    }
    closed: dict[tuple[int, ...], list[Row]] = collections.defaultdict(list)
    for row in exam:
        if row.terms:
            closed[row.terms[:SHOWN]].append(row)
    known, ideas = {row.terms[:SHOWN] for row in practice}, report["ideas"]
    made["ideas"] = {
        "given": len(ideas),
        "met": met(ideas, closed, known),
        "met_by_habit": met(twin_ideas(ideas, report["seed"]), closed, known) if closed else 0,
    }
    made["measures"] = measures(made)
    return made


def whole(place: str, practice: Sequence, exam: Sequence, **settings: Any) -> dict[str, Any]:
    return judge(life(place, practice, exam, **settings), practice, exam)


def measures(report: dict[str, Any]) -> dict[str, Any]:
    if report["failed"] or len(report["exams"]) != PARTS + 1:
        return {}
    right = [e["right"] for e in report["exams"]]
    last, half = report["exams"][-1], PARTS // 2
    first_half, second_half = right[half] - right[0], right[-1] - right[half]
    claimed = last["right"] + last["false"]
    return {
        "right": right[-1],
        "false_share": round(last["false"] / claimed, 3) if claimed else 0.0,
        "value_of_memory": right[-1] - right[0],
        "gain_first_half": first_half,
        "gain_second_half": second_half,
        "new_solutions": len(set(last["solved"]) - set(report["exams"][0]["solved"])),
        "ideas_over_habit": report["ideas"]["met"] - report["ideas"]["met_by_habit"],
    }


def store(path: Path, practice: Sequence[Row], exam: Sequence[Row]) -> None:
    """A bundle for the job that runs participants: of the exam only the terms that may be told."""
    cut = [Row(row.id, row.family, row.terms[: SHOWN + QUESTIONS]) for row in exam]
    path.write_text(
        json.dumps([[[r.id, r.family, r.terms] for r in part] for part in (practice, cut)]), encoding="utf-8"
    )


def fetch(path: Path) -> tuple[list[Row], list[Row]]:
    practice, exam = json.loads(path.read_text(encoding="utf-8"))
    return tuple([Row(name, family, tuple(terms)) for name, family, terms in part] for part in (practice, exam))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("work", choices=["run", "prepare", "live", "judge", "overlap"])
    parser.add_argument("--worlds", type=Path, help="folder with the packs; run, prepare and judge")
    parser.add_argument("--bundle", type=Path, help="folder with the bundles; prepare and live")
    parser.add_argument("--reports", type=Path, help="folder with the reports of all lives; judge")
    parser.add_argument("--world", choices=sorted(WORLDS))
    parser.add_argument("--participant")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--life", type=float, default=900)
    parser.add_argument("--sitting", type=float, default=60)
    parser.add_argument("--arm", choices=sorted(ARMS), default="full")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--start", type=Path, help="memory a life starts from; live in a relay")
    parser.add_argument("--keep", type=Path, help="where the memory of a life is left; live in a relay")
    parser.add_argument("--link", type=int, default=0, help="place of a life in a relay, from 1")
    args = parser.parse_args()
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    if args.work == "prepare":
        args.bundle.mkdir(parents=True, exist_ok=True)
        for name, pack in WORLDS.items():
            if pack:
                store(args.bundle / f"{name}.json", *worlds(args.worlds, name))
        return 0
    if args.work == "judge":
        rows, made = {name: worlds(args.worlds, name) for name in WORLDS}, []
        for path in sorted(args.reports.rglob("*.json")):
            report = json.loads(path.read_text(encoding="utf-8"))
            made.append(judge(report, *rows[report["world"]]))
            for exam in made[-1]["exams"]:
                del exam["solved"]  # which sequences were solved stays with the judge
        args.out.write_text(json.dumps(made) + "\n", encoding="utf-8")
        for one in made:
            print(line(one))
        return 0
    if args.work == "overlap":
        rows, made = {name: worlds(args.worlds, name) for name in WORLDS}, []
        for path in sorted(args.reports.rglob("*.json")):
            report = json.loads(path.read_text(encoding="utf-8"))
            exams = judge(report, *rows[report["world"]])["exams"]
            keys = ("world", "participant", "arm", "seed")
            made.append(
                {
                    **{k: report[k] for k in keys},
                    "exams": [
                        solutions(e, r, rows[report["world"]][1]) for e, r in zip(exams, report["exams"], strict=True)
                    ],
                }
            )
        args.out.write_text(json.dumps(made) + "\n", encoding="utf-8")
        return 0
    if args.work == "live" and args.world != "devices":
        practice, exam = fetch(args.bundle / f"{args.world}.json")
    else:
        practice, exam = worlds(args.worlds, args.world)
    report = {
        "world": args.world,
        **life(
            f"tournament.participants.{args.participant}",
            practice,
            exam,
            seed=args.seed,
            life=args.life,
            sitting=args.sitting,
            arm=args.arm,
            say=lambda text: print(text, flush=True),
            start=args.start,
            keep=args.keep,
            link=args.link,
        ),
    }
    if args.work == "run":
        report = judge(report, practice, exam)
        print(line(report))
    if args.out:
        args.out.write_text(json.dumps(report) + "\n", encoding="utf-8")
    if report["failed"]:
        print(report["failed"])
    return 1 if report["failed"] and args.work == "run" else 0


def solutions(judged: dict[str, Any], report: dict[str, Any], rows: Sequence) -> dict[str, Any]:
    """What was solved with which program, the sure answers that were false, and what was found but not claimed."""
    right = {name: report["answers"][name][0] for name in judged["solved"]}
    false = [name for name, (_, sure) in report["answers"].items() if sure and name not in right]
    unsure = {name: program for name, (program, sure) in report["answers"].items() if not sure}
    held = {row.id: unsure[row.id] for row in rows if row.id in unsure and fits(unsure[row.id], row)}
    return {"right": right, "false": false, "held_right": held, "held_false": len(unsure) - len(held)}


def line(report: dict[str, Any]) -> str:
    exams = " ".join(f"{e['right']}/{e['false']}" for e in report["exams"])
    ideas = report["ideas"]
    return (
        f"{report['world']:9} {report['participant']:12} {report['arm']:7} seed {report['seed']}  right/false {exams}"
        f"  ideas {ideas['met']}:{ideas['met_by_habit']} of {ideas['given']}  {'FAILED' if report['failed'] else ''}"
    )


if __name__ == "__main__":
    raise SystemExit(main())
