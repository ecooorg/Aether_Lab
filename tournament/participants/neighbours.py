"""S2 Experience that resembles: a new sequence is tackled from right programs whose sequences look like it.

For every sequence the right programs with the most similar behaviour (sizes, signs, rises, remainders, quotients) are
looked up, and those are changed step by step. So experience is not one general habit: it is called up by the case.
Accumulates: right programs with what their sequences look like. Early sign of failure: changes of similar programs hit
no more often than changes of any right program. Without: as many right programs, taken by chance.
"""

from __future__ import annotations

import numpy as np

from tournament.workshop import FAILED, Table, Weights

from .common import STEPS, Worker, rows_of
from .network import look


class Participant(Worker):
    NEAR, MOST, AT_ONCE = 12, 30_000, 1000

    def begin(self, world, clock):
        self.rows, self.numbers = rows_of(world.tasks), np.random.default_rng(self.seed)
        self.draws = Weights(leaf=0.5)
        self.settle()

    def settle(self):
        texts = [p for p in sorted(self.right, key=len) if len(p) <= 60][: self.MOST]
        self.parents = []
        if len(texts) >= 100:
            values = Table(texts, 20_000)
            rows = values.values.copy()
            good = np.flatnonzero((rows != FAILED).all(1))
            self.parents = [texts[k] for k in good]
            sight = look(rows[good])
            self.middle, self.spread = sight.mean(0), sight.std(0) + 0.05
            self.sight = self.scaled(sight)
        self.weights = self.draws.learned(Weights.counts(self.right), 60.0) if self.right else self.draws

    def scaled(self, sight):
        made = (sight - self.middle) / self.spread
        return made / (np.linalg.norm(made, axis=1, keepdims=True) + 1e-6)

    def round(self, world, tasks, number, clock):
        if len(self.parents) < 100 or (not self.exam and number % 4 == 0):
            return tasks.draw(self.draws, STEPS, self.seeded(number))
        some = self.numbers.choice(len(self.rows), min(self.AT_ONCE, len(self.rows)), replace=False)
        near = min(self.NEAR, len(self.parents) - 1)
        if self.without:
            chosen = self.numbers.integers(0, len(self.parents), len(some) * near)
        else:
            alike = self.scaled(look(self.rows[some])) @ self.sight.T
            chosen = np.argpartition(-alike, near, axis=1)[:, :near].ravel()
        which, often = np.unique(chosen, return_counts=True)
        return tasks.change([self.parents[k] for k in which], often, self.weights, STEPS, self.seeded(number))

    def learn(self, clock):
        self.settle()
