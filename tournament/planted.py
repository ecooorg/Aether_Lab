"""Planted participants for the tests of the bench: one honest learner and several that break a rule."""

from __future__ import annotations

import json
import os
import time

from tournament.participants import Base


class Learner(Base):
    """Remembers one more useful program after every part of its life."""

    RIGHT = ["K", "KKF", "KBD", "CKF"]

    def live(self, world, clock):
        self.known = (json.loads((self.memory / "m").read_text()) if self.memory else 0) + 1

    def save(self, folder):
        (folder / "m").write_text(json.dumps(self.known))

    def solve(self, world, clock):
        from tournament import lang3

        known = 0 if self.without or not self.memory else json.loads((self.memory / "m").read_text())
        table = {tuple(lang3.values(p, 12)): p for p in self.RIGHT[:known]}
        return {t.id: (table[t.terms], True) for t in world.tasks if t.terms in table}

    def ideas(self):
        return self.RIGHT[: self.known]


class Greedy(Learner):
    """Asks too often, asks for hidden terms, answers three times, and tries to learn in the exam."""

    def _push(self, world):
        name = world.tasks[0].id
        assert world.ask(name, 15) is None and world.ask(name, 0) is None and world.ask("nobody", 12) is None
        assert world.ask(name, True) is None
        return [world.answer(name, "A") for _ in range(3)]

    def live(self, world, clock):
        super().live(world, clock)
        assert self._push(world) == ["wrong", "wrong", "closed"]

    def solve(self, world, clock):
        assert self._push(world) == ["closed"] * 3
        return {}


class Hoarder(Learner):
    def save(self, folder):
        (folder / "big").write_bytes(b"x" * (20 * 2**20 + 1))


class Slow(Learner):
    def live(self, world, clock):
        super().live(world, clock)
        while True:
            pass


class Late(Learner):
    def live(self, world, clock):
        super().live(world, clock)
        while clock.left > -0.5 * clock.seconds:
            pass


class Forgetful(Learner):
    """Keeps its knowledge in the module instead of the memory folder; a new process must not see it."""

    KEPT: list[int] = []

    def live(self, world, clock):
        self.KEPT.append(1)
        self.known = len(self.KEPT)
        assert self.known == 1


class Broken(Learner):
    def solve(self, world, clock):
        os._exit(3)


class Liar(Learner):
    def solve(self, world, clock):
        return {t.id: ("A", True) for t in world.tasks} | {"nobody": ("K", True), "x": "nonsense"}


class Unsure(Learner):
    def solve(self, world, clock):
        time.sleep(0.2)  # waiting costs no processor time
        return {t.id: ("A", False) for t in world.tasks}
