"""Control: draws random programs until the time is over and remembers what was right."""

from __future__ import annotations

import itertools
import json
import random

from tournament import lang3

from . import Base
from .listing import ask_and_choose

INNER = [letter for letter in lang3.LETTERS if lang3.ARITY[letter]]


def draw(rng: random.Random, size: int) -> str:
    choice = [letter for letter in INNER if lang3.ARITY[letter] < size]
    if not choice:
        return rng.choice("ABCKL")
    letter = rng.choice(choice)
    cuts = [0, *sorted(rng.sample(range(1, size - 1), lang3.ARITY[letter] - 1)), size - 1]
    return "".join(draw(rng, b - a) for a, b in itertools.pairwise(cuts)) + letter


class Participant(Base):
    def __init__(self, memory, seed, without=False):
        super().__init__(memory, seed, without)
        self.found: list[str] = json.loads((memory / "found.json").read_text()) if memory else []

    def _search(self, world, clock, reserve: float):
        rng, rows = random.Random(self.seed), {}
        for task in world.tasks:
            rows.setdefault(task.terms, []).append(task)
        fitting: dict[str, list[str]] = {}
        known = iter([] if self.without else self.found)
        while clock.left > reserve:
            for _ in range(200):
                program = next(known, None) or draw(rng, rng.randint(3, 14))
                for task in rows.get(tuple(lang3.values(program, 12, 2_000)), ()):
                    fitting.setdefault(task.id, []).append(program)
        return fitting

    def live(self, world, clock):
        tasks = {task.id: task for task in world.tasks}
        for name, programs in self._search(world, clock, clock.seconds * 0.05).items():
            best = ask_and_choose(world, tasks[name], sorted(set(programs), key=len)[:6])
            if best and world.answer(name, best) == "right" and best not in self.found:
                self.found.append(best)

    def solve(self, world, clock):
        tasks, made = {task.id: task for task in world.tasks}, {}
        for name, programs in self._search(world, clock, clock.seconds * 0.05).items():
            if best := ask_and_choose(world, tasks[name], sorted(set(programs), key=len)[:6]):
                made[name] = (best, True)
        return made

    def save(self, folder):
        (folder / "found.json").write_text(json.dumps(self.found))

    def ideas(self):
        return self.found[-200:]
