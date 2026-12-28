"""T7 An archive of the unlike: collects programs that behave differently from all others and solves by the way.

Every kind of behaviour (growth, signs, remainders, rises, repeats) has one cell with the shortest program known for it.
New programs are changes of old ones, taken from cells that were visited least. Choice of its own: which cell.
Accumulates: stepping stones. Early sign of failure: new cells bring no new right answers.
Without: the archive stays as it was after its first thousand programs.
"""

from __future__ import annotations

from tournament.workshop import Archive, Weights, draw_many

from .common import STEPS, Worker


class Participant(Worker):
    MOST = 400_000
    FIRST = 1000

    def begin(self, world, clock):
        self.cells = Archive(self.MOST)
        self.draws = Weights(leaf=0.5)
        self.cells.add(self.stored.get("cells") or draw_many(self.draws, self.FIRST, 77, 14)[0])

    def round(self, world, tasks, number, clock):
        return self.cells.run(
            tasks,
            self.draws,
            STEPS,
            self.seeded(number),
            chance=self.choice == "chance",
            grow=not (self.exam or self.without),
        )

    def learn(self, clock):
        if not self.without:
            self.cells.add([p for p in self.fresh if len(p) <= 48])
            self.fresh = []

    def others(self):
        return [p for p, _ in self.cells.programs()] if self.exam else []

    def keep(self):
        return {"cells": [p for p, _ in self.cells.programs()]}
