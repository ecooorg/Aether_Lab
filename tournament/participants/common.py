"""What all prototypes share, so that they differ in their idea alone: choosing among programs that fit, questions,
a belief about when an answer is right, and memory. None of it is a participant."""

from __future__ import annotations

import gzip
import json
import math
import random
import tempfile
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import numpy as np

from tournament import lang3
from tournament.workshop import Table, Tasks, Weights

from . import Base

STEPS = 40_000_000  # of one call of a tool, well under a second


def told(terms: Sequence[int]) -> float:
    """Bits the shown terms carry, by the simplest of themselves and their first two differences."""
    rows, best = list(terms), math.inf
    for k in range(3):
        best = min(best, sum(math.log2(1 + abs(x)) for x in rows) + 4 * k)
        rows = [b - a for a, b in zip(rows, rows[1:], strict=False)]
    return best


def sight(asked: int, size: int, bits: int) -> np.ndarray:
    return np.array([1.0, asked / 3, size / 20, max(-6.0, min(12.0, bits / 8)) / 4])


def calibrated(cases: Sequence[Sequence[int]]) -> np.ndarray:
    """Chance to be right, by questions asked, length and surprise; close to the first guess while cases are few."""
    x, y = np.array([sight(*c[:3]) for c in cases]), np.array([c[3] for c in cases], float)
    start = np.array([0.0, 0.0, 0.0, -2.4])
    w = start.copy()
    for _ in range(200):  # Newton, with short steps so that it cannot run away
        p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
        slope = x.T @ (p - y) + (w - start)
        step = np.linalg.solve((x * (p * (1 - p))[:, None]).T @ x + np.eye(4), slope)
        size = float(np.linalg.norm(step))
        w -= step * min(1.0, 0.5 / (size + 1e-12))
        if size < 1e-6:
            break
    return w


class Aside:
    """The world, seen with only some of its sequences."""

    def __init__(self, world, tasks: Sequence) -> None:
        self.tasks, self._world = tuple(tasks), world

    def ask(self, task, place):
        return self._world.ask(task, place)

    def answer(self, task, program):
        return self._world.answer(task, program)


class Part:
    """Some seconds of another clock."""

    def __init__(self, clock, seconds: float) -> None:
        self._clock, self._start, self.seconds = clock, clock.used, seconds

    @property
    def used(self) -> float:
        return self._clock.used - self._start

    @property
    def left(self) -> float:
        return self.seconds - self.used


class Worker(Base):
    FILE = "memory.json.gz"
    KEEP = 60_000  # right programs
    ASIDE, MOCK = (
        2000,
        0.2,
    )  # practice sequences set aside in a part of life, and the share of its time their exam takes
    shared_table = None  # a table of short programs that a team gives to its members

    def __init__(self, memory: Path | None, seed: int, without: bool = False, choice: str = "own") -> None:
        super().__init__(memory, seed, without, choice)
        self.off = without  # the arm as asked for; ``without`` may be put to another use by a participant
        self.stored = json.loads(gzip.decompress((memory / self.FILE).read_bytes())) if memory else {}
        self.right: dict[str, int] = self.stored.get("right", {})  # program -> sequences it was right for
        self.belief: dict[str, list[int]] = self.stored.get("belief", {})
        self.fresh: list[str] = []  # right for the first time in this part of life
        self.weights = Weights()
        self.cases: list[list[int]] = self.stored.get("cases", [])  # questions, letters, bits, right
        self.scale: np.ndarray | None = None
        self.marked: list[tuple[str, str, str]] = []

    # ---- answers -----------------------------------------------------------------------------------------------------
    def _bucket(self, program: str, terms: Sequence[int], asked: int) -> str:
        bits = 3 * len(program) - told(terms)
        return f"{max(-6, min(12, round(bits / 8)))}:{asked}:{len(program)}:{round(bits)}"

    def trust(self, bucket: str) -> float:
        level, asked, size, bits = map(int, bucket.split(":"))
        start = 0.6 * level
        if self.cases:  # learned from exams the participant gave itself
            if self.scale is None:
                self.scale = calibrated(self.cases)
            return 1 / (1 + math.exp(-float(self.scale @ sight(asked, size, bits))))
        right, wrong = self.belief.get(f"{level}:{asked}", (0, 0))
        return (right + 6 / (1 + math.exp(start))) / (right + wrong + 6)

    def mock(self, tasks: Sequence, world, clock, seconds: float) -> None:
        """An exam on practice sequences set aside, with the memory as it is now. In practice the easy sequences are
        solved early and the hard ones are answered again and again, so verdicts of practice say too little about how
        far to trust an answer to a sequence seen for the first time."""
        with tempfile.TemporaryDirectory() as folder:
            self.save(Path(folder))
            twin = type(self)(Path(folder), self.seed, self.off, self.choice)
            aside = Aside(world, tasks)
            twin.solve(aside, Part(clock, seconds))
        solved = set()
        for name, program, bucket in twin.marked:
            verdict = world.answer(name, program)
            if verdict != "closed":
                self.cases.append([*map(int, bucket.split(":")[1:]), int(verdict == "right")])
            if verdict == "right":
                solved.add(name)
        self.scale = None
        self.examined(tasks, solved)

    def examined(self, tasks: Sequence, solved: set[str]) -> None:
        """Hears which sequences of its own exam it solved."""

    def set_aside(self, world) -> tuple[Aside, Sequence]:
        """Another part of practice for every part of life."""
        order = list(world.tasks)
        random.Random(f"aside:{self.seed}:{len(self.cases)}").shuffle(order)
        count = min(self.ASIDE, len(order) // 5)
        return Aside(world, order[count:]), order[:count]

    def choose(self, world, task, programs: Iterable[str], per_term: int = 50_000) -> tuple[str, str] | None:
        """The shortest program that survives the questions, and the bucket of trust it falls into."""
        ahead = {}
        for p in sorted(set(programs), key=lambda p: (len(p), p))[:8]:
            v = lang3.values(p, 15, per_term) if len(p) <= lang3.MOST_LETTERS else [None]
            if None not in v and tuple(v[:12]) == task.terms:
                ahead[p] = v[12:]
        asked = 0
        for place in (14, 13, 12):
            if not ahead:
                return None
            term = world.ask(task.id, place)
            if term is not None:
                asked += 1
                ahead = {p: v for p, v in ahead.items() if v[place - 12] == term}
        if not ahead:
            return None
        best = min(ahead, key=lambda p: (len(p), p))
        return best, self._bucket(best, task.terms, asked)

    def harvest(
        self,
        world,
        tasks: Sequence,
        hits: Iterable[tuple],
        done: set[str],
        credit: Callable[[tuple, bool], None] | None = None,
    ) -> int:
        """Practice: answers every sequence that was hit and learns from the verdicts. ``done`` grows."""
        by: dict[int, list[tuple]] = defaultdict(list)
        for hit in hits:
            by[hit[0]].append(hit)
        count = 0
        for k, group in by.items():
            task = tasks[k]
            if task.id in done:
                continue
            made = self.choose(world, task, [h[1] for h in group])
            if made is None:
                continue
            program, bucket = made
            verdict = world.answer(task.id, program)
            if verdict == "closed":
                done.add(task.id)
                continue
            row = self.belief.setdefault(":".join(bucket.split(":")[:2]), [0, 0])
            row[verdict != "right"] += 1
            if verdict == "right":
                done.add(task.id)
                count += 1
                if program not in self.right:
                    self.fresh.append(program)
                self.right[program] = self.right.get(program, 0) + 1
            if credit:
                credit(next(h for h in group if h[1] == program), verdict == "right")
        return count

    def sheet(self, world, tasks: Sequence, hits: Iterable[tuple]) -> dict[str, tuple[str, bool]]:
        by: dict[int, list[str]] = defaultdict(list)
        for hit in hits:
            by[hit[0]].append(hit[1])
        made = {}
        for k, programs in by.items():
            best = self.choose(world, tasks[k], programs)
            if best:
                self.marked.append((tasks[k].id, *best))
                made[tasks[k].id] = (best[0], self.trust(best[1]) >= 0.5)
        return made

    # ---- a life and an exam in rounds; a prototype fills in ``round`` ---------------------------------------
    def begin(self, world, clock) -> None:
        """Before the first round."""

    def round(self, world, tasks: Tasks, number: int, clock) -> Iterable[tuple]:
        """Hits (row, program, source, how) of one short search."""
        return []

    def credit(self, hit: tuple, right: bool) -> None:
        """Hears what came of an answer."""

    def others(self) -> list[str]:
        """Programs in memory besides those that were right."""
        return []

    def learn(self, clock) -> None:
        """Between rounds, now and then: turns what was found into something that helps later."""

    def live(self, world, clock) -> None:
        world, aside = self.set_aside(world)
        tasks, done = Tasks([t.terms for t in world.tasks]), set()
        self.exam = False
        self.begin(world, clock)
        number, next_time = 0, clock.seconds * 0.04
        while clock.left > max(2.0, clock.seconds * 0.02) + clock.seconds * self.MOCK:
            self.harvest(world, world.tasks, self.round(world, tasks, number, clock), done, self.credit)
            number += 1
            if clock.used > next_time:
                self.learn(clock)
                next_time = clock.used + clock.seconds * 0.08
        self.learn(clock)
        self.mock(aside, world, clock, clock.seconds * self.MOCK)

    def solve(self, world, clock) -> dict[str, tuple[str, bool]]:
        tasks, hits, number = Tasks([t.terms for t in world.tasks]), [], 0
        self.exam = True
        self.begin(world, clock)
        hits += self.recall(rows_of(world.tasks))
        while clock.left > max(1.5, clock.seconds * 0.08) and len(hits) < 400_000:
            hits += self.round(world, tasks, number, clock)
            number += 1
        return self.sheet(world, world.tasks, hits)

    def recall(self, rows: np.ndarray) -> list[tuple]:
        """Every program at hand is held against every sequence first."""
        known = Table([*self.right, *self.others()])
        return [(k, known.text(e), -1, 0) for k, row in enumerate(known.look(rows)) for e in row if e >= 0]

    # ---- memory ------------------------------------------------------------------------------------------------------
    def keep(self) -> dict:
        return {}

    def save(self, folder: Path) -> None:
        right = dict(sorted(self.right.items(), key=lambda kv: (-kv[1], len(kv[0])))[: self.KEEP])
        text = json.dumps(
            {"right": right, "belief": self.belief, "cases": self.cases, **self.keep()}, separators=(",", ":")
        )
        (folder / self.FILE).write_bytes(gzip.compress(text.encode(), 6))

    def ideas(self) -> list[str]:
        return sorted(self.right, key=lambda p: (-self.right[p], len(p)))[:200]

    def seeded(self, number: int) -> int:
        return (self.seed * 1_000_003 + number * 7919 + 17) & (2**63 - 1)


def rows_of(tasks: Sequence) -> np.ndarray:
    return np.array([t.terms for t in tasks], np.int64).reshape(-1, 12)
