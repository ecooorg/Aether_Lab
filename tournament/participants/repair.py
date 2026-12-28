"""T5 Repair by the error: takes a program that is wrong, looks at the error itself as a sequence, and explains that.

For a sequence t and a known program p the error may be t - p, p - t, t / p, t * p or t + p. If the error is a
sequence the
agent can write, p is repaired. Accumulates: which programs are good to start from and which kind of repair works, and
solved programs as new starting points, so that repairs build on repairs.
Early sign of failure: starting points learned in practice repair no more unseen sequences than the shortest programs.
Without: the shortest programs in order as starting points; nothing learned is used.
"""

from __future__ import annotations

import numpy as np

from tournament import lang3
from tournament.workshop import Table

from .common import Worker, rows_of


class Participant(Worker):
    TABLE = 1_200_000
    BLOCK = 1500

    def begin(self, world, clock):
        self.table = self.shared_table or Table(lang3.Listing(self.TABLE, 10**10))
        self.worth: dict[str, list[int]] = self.stored.get("worth", {})  # starting point -> right, wrong
        self.rows, self.numbers = rows_of(world.tasks), np.random.default_rng(self.seed)
        self.plain = 0
        self.settle()

    def settle(self):
        known = (
            []
            if self.without
            else sorted(self.worth, key=lambda p: (-self.worth[p][0] / (2 + sum(self.worth[p])), len(p)))
        )
        fresh = [] if self.without else [p for p in sorted(self.right, key=len) if p not in self.worth and len(p) < 45]
        self.starts = known[:12_000] + fresh[:12_000]
        self.known = Table(self.starts) if self.starts else None  # kept, since the values are its memory
        self.values = self.known.values if self.known else np.empty((0, 12), np.int64)
        self.turn = 0

    def round(self, world, tasks, number, clock):
        if number == 0:
            return [
                (k, self.table.text(e), -1, 0) for k, r in enumerate(self.table.look(self.rows)) for e in r if e >= 0
            ]
        some = np.arange(len(self.rows))
        if not self.exam:
            some = self.numbers.choice(len(self.rows), min(3000, len(self.rows)), replace=False)
        learned = self.turn < len(self.starts) and (self.exam or number % 2)
        if learned:
            a = self.turn
            self.turn += self.BLOCK
            parts, name = self.values[a : a + self.BLOCK], lambda k: self.starts[a + k]
        else:
            if not self.exam and self.turn >= len(self.starts):
                self.turn = 0
            a = self.plain if self.exam else int(abs(self.numbers.normal(0, 30_000))) % (self.table.count - self.BLOCK)
            self.plain += self.BLOCK
            if a >= self.table.count:
                return tasks.draw(self.weights, 40_000_000, self.seeded(number))
            parts, name = self.table.values[a : a + self.BLOCK], lambda k: self.table.text(a + k)
        found, _ = self.table.join(self.rows[some], parts, per_row=3)
        self.names = {}
        made = []
        for r, p, kind, q in found:
            text = Table.write(name(int(p)), int(kind), self.table.text(int(q)))
            if len(text) <= 120:
                self.names[text] = name(int(p))
                made.append((int(some[r]), text, int(p), int(kind)))
        return made

    def credit(self, hit, right):
        start = getattr(self, "names", {}).get(hit[1])
        if start is not None:
            self.worth.setdefault(start, [0, 0])[not right] += 1

    def learn(self, clock):
        self.settle()

    def keep(self):
        best = sorted(self.worth.items(), key=lambda kv: -kv[1][0])[:40_000]
        return {"worth": {} if self.without else dict(best)}
