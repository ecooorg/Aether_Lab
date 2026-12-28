"""P6 Goals by its own forecast: `seeker` that sets its goals by what its model of itself says it can solve.

At the end of every part of life it sits an exam on practice sequences set aside and learns from it, like `knower`,
which sequences it can solve. A goal then goes to the group whose unsolved sequences it believes most in, and the goal
half of a round is drawn mostly from those of the group it believes in most. A fifth of the goals still go to any
group. Accumulates: what `seeker` accumulates, the cases of its exams and a small model of itself. Early sign of
failure: it asks for what it already can do nearly, and the exam does not rise. Without: `seeker` as it is, which
learns the same model for its forecast but does not steer by it.
"""

from __future__ import annotations

import numpy as np

from . import knower, seeker
from .common import Worker


class Participant(seeker.Participant):
    def __init__(self, memory, seed, without=False, choice="own"):
        Worker.__init__(self, memory, seed, False, choice)  # `library` keeps its own mechanism in either arm
        self.off = without
        self.seen: list[list[float]] = self.stored.get("seen", [])

    def examined(self, tasks, solved):
        if not tasks:
            return
        made = np.round(knower.sights(tasks), 3).tolist()
        rows = [[*row, int(t.id in solved)] for row, t in zip(made, tasks, strict=True)]
        self.seen = (self.seen + rows)[-knower.CASES :]

    def begin(self, world, clock):
        super().begin(world, clock)
        model = self.stored.get("model")
        self.belief_in = None
        if model and world.tasks:
            value = knower.sights(world.tasks) @ np.array(model)
            self.belief_in = 1 / (1 + np.exp(-np.clip(value, -30, 30)))

    def forecast(self, tasks):
        return knower.Participant.forecast(self, tasks) if self.stored.get("model") else {}

    def pick_group(self, allowed: np.ndarray, open_: np.ndarray) -> int:
        if self.off or self.belief_in is None:
            return super().pick_group(allowed, open_)
        groups = len(self.record)
        total = np.bincount(self.group[open_], weights=self.belief_in[open_], minlength=groups)
        left = np.bincount(self.group[open_], minlength=groups)
        return int(allowed[np.argmax(total[allowed] / np.maximum(left[allowed], 1))])

    def goal_rows(self, mine: np.ndarray, count: int) -> np.ndarray:
        if self.off or self.belief_in is None or len(mine) <= count:
            return super().goal_rows(mine, count)
        weight = self.belief_in[mine] ** 2 + 1e-9
        return self.numbers.choice(mine, count, replace=False, p=weight / weight.sum())

    def keep(self):
        made = {**super().keep(), "seen": self.seen}
        if len(self.seen) >= 200:
            cases = np.array(self.seen)
            made["model"] = np.round(knower.fitted(cases[:, :-1], cases[:, -1]), 5).tolist()
        return made
