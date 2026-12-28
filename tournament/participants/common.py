"""What all prototypes share, so that they differ in their idea alone: choosing among programs that fit, questions,
a belief about when an answer is right, and memory. None of it is a participant."""

from __future__ import annotations

import gzip
import json
import math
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


class Worker(Base):
    FILE = "memory.json.gz"
    KEEP = 60_000  # right programs

    def __init__(self, memory: Path | None, seed: int, without: bool = False, choice: str = "own") -> None:
        super().__init__(memory, seed, without, choice)
        self.stored = json.loads(gzip.decompress((memory / self.FILE).read_bytes())) if memory else {}
        self.right: dict[str, int] = self.stored.get("right", {})  # program -> sequences it was right for
        self.belief: dict[str, list[int]] = self.stored.get("belief", {})
        self.fresh: list[str] = []  # right for the first time in this part of life
        self.weights = Weights()

    # ---- answers -----------------------------------------------------------------------------------------------------
    def _bucket(self, program: str, terms: Sequence[int], asked: int) -> str:
        return f"{max(-6, min(12, round((3 * len(program) - told(terms)) / 8)))}:{asked}"

    def trust(self, bucket: str) -> float:
        right, wrong = self.belief.get(bucket, (0, 0))
        level = int(bucket.split(":")[0])
        start = 1 / (1 + math.exp(0.6 * level))
        return (right + 6 * start) / (right + wrong + 6)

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
            row = self.belief.setdefault(bucket, [0, 0])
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
        tasks, done = Tasks([t.terms for t in world.tasks]), set()
        self.exam = False
        self.begin(world, clock)
        number, next_time = 0, clock.seconds * 0.04
        while clock.left > max(2.0, clock.seconds * 0.02):
            self.harvest(world, world.tasks, self.round(world, tasks, number, clock), done, self.credit)
            number += 1
            if clock.used > next_time:
                self.learn(clock)
                next_time = clock.used + clock.seconds * 0.08
        self.learn(clock)

    def solve(self, world, clock) -> dict[str, tuple[str, bool]]:
        tasks, hits, number = Tasks([t.terms for t in world.tasks]), [], 0
        self.exam = True
        self.begin(world, clock)
        known = Table([*self.right, *self.others()])  # every program at hand is held against every sequence first
        found = known.look(rows_of(world.tasks))
        hits += [(k, known.text(e), -1, 0) for k, row in enumerate(found) for e in row if e >= 0]
        while clock.left > max(1.5, clock.seconds * 0.08) and len(hits) < 400_000:
            hits += self.round(world, tasks, number, clock)
            number += 1
        return self.sheet(world, world.tasks, hits)

    # ---- memory ------------------------------------------------------------------------------------------------------
    def keep(self) -> dict:
        return {}

    def save(self, folder: Path) -> None:
        right = dict(sorted(self.right.items(), key=lambda kv: (-kv[1], len(kv[0])))[: self.KEEP])
        text = json.dumps({"right": right, "belief": self.belief, **self.keep()}, separators=(",", ":"))
        (folder / self.FILE).write_bytes(gzip.compress(text.encode(), 6))

    def ideas(self) -> list[str]:
        return sorted(self.right, key=lambda p: (-self.right[p], len(p)))[:200]

    def seeded(self, number: int) -> int:
        return (self.seed * 1_000_003 + number * 7919 + 17) & (2**63 - 1)


def rows_of(tasks: Sequence) -> np.ndarray:
    return np.array([t.terms for t in tasks], np.int64).reshape(-1, 12)
