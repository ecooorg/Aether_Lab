"""T6 Teacher and pupil by the rule of PowerPlay (Schmidhuber 2011): always the simplest task that is still too hard.

The pupil solves a sequence when it is in his library or one step from two entries of it. The teacher invents programs
and looks for the shortest whose sequence the pupil cannot solve yet. That program enters the library, so the task
becomes solvable, and all earlier tasks are checked to be still solvable. No real sequence is needed for this; practice
only tells how much to trust an answer. Choice of its own: which unsolved task comes next.

Accumulates: a library of sequences that do not follow from each other. The check of old tasks is a sample of 300.
Early sign of failure: on unseen sequences the library is no better than as many random programs.
Without: the library takes random programs, solvable or not.
"""

from __future__ import annotations

import numpy as np

from tournament.workshop import Table, Weights, draw_many

from .common import Worker, rows_of


class Participant(Worker):
    MOST = 150_000

    def begin(self, world, clock):
        self.library: list[str] = self.stored.get("library", ["A", "B", "C", "K"])
        self.known = set(self.library)
        self.old: list[list[int]] = self.stored.get("old", [])
        self.lost = self.stored.get("lost", 0)
        self.rows, self.numbers = rows_of(world.tasks), np.random.default_rng(self.seed)
        self.draws = Weights(leaf=0.5)
        self.settle()
        self.parts = 0

    def settle(self):
        self.table = Table(self.library)

    def solvable(self, rows: np.ndarray, parts: int = 3000) -> np.ndarray:
        made = self.table.look(rows)[:, 0] >= 0
        open_rows = np.flatnonzero(~made)
        if len(open_rows):
            found, _ = self.table.join(rows[open_rows], self.table.values[:parts], per_row=1)
            made[open_rows[found[:, 0]]] = True
        return made

    def teach(self, number: int) -> None:
        """One lesson: many inventions, of which the simplest unsolved ones are taken up."""
        programs, values = draw_many(self.draws, 6000, self.seeded(number), 12 + min(28, len(self.library) // 2000))
        fine = (values.max(1) - values.min(1) > 2) & (np.abs(values).max(1) < 2**50)
        order = [k for k in np.flatnonzero(fine) if programs[k] not in self.known]
        if self.without:
            chosen = self.rng.sample(order, min(400, len(order)))
        else:
            hard = ~self.solvable(values[order])
            order = [k for k, h in zip(order, hard, strict=True) if h]
            if self.choice == "chance":
                chosen = self.rng.sample(order, min(400, len(order)))
            else:
                chosen = sorted(order, key=lambda k: (len(programs[k]), programs[k]))[:400]
        seen = set()
        for k in chosen:
            mark = values[k].tobytes()
            if mark not in seen and len(self.library) < self.MOST:
                seen.add(mark)
                self.library.append(programs[k])
                self.known.add(programs[k])
                if self.rng.random() < 0.02:
                    self.old.append(values[k].tolist())
        self.settle()

    def round(self, world, tasks, number, clock):
        if not self.exam:
            self.teach(number)
            some = self.numbers.choice(len(self.rows), min(2500, len(self.rows)), replace=False)
            a = int(self.numbers.integers(0, max(1, len(self.library) - 1500)))
        else:
            some, a = np.arange(len(self.rows)), self.parts
            self.parts += 1500
            if a >= len(self.library):
                return tasks.draw(self.draws, 40_000_000, self.seeded(number))
        made = []
        if number == 0 or not self.exam:
            made = [
                (int(some[k]), self.library[e], -1, 0)
                for k, r in enumerate(self.table.look(self.rows[some]))
                for e in r
                if e >= 0
            ]
        found, _ = self.table.join(self.rows[some], self.table.values[a : a + 1500], per_row=3)
        return made + [
            (int(some[r]), Table.write(self.library[a + p], int(kind), self.library[q]), -1, 1)
            for r, p, kind, q in found
        ]

    def learn(self, clock):
        if self.old:  # the rule of PowerPlay: nothing learned may be lost
            sample = np.array(self.rng.sample(self.old, min(300, len(self.old))), np.int64)
            self.lost += int((~self.solvable(sample)).sum())

    def keep(self):
        return {"library": self.library, "old": self.old[-3000:], "lost": self.lost}

    def ideas(self):
        return self.library[-200:]
