"""S1 A library written by experience: what lies ready is chosen by what was useful, not by what is short.

Every prototype of round 1 leans on the same table of the shortest programs. Here most of the table is drawn from the
habits and the shared parts of right programs, so the table itself is what is learned, and it is richer for sequences
never seen. Accumulates: up to a million programs, one for each sequence they make. Early sign of failure: entries that
experience added explain no more unseen sequences than short ones. Without: a table of the same size with the shortest.
"""

from __future__ import annotations

import lzma

import numpy as np

from tournament import lang3
from tournament.workshop import Table, Weights, draw_many, templates

from .common import Worker, rows_of


def marks(rows: np.ndarray) -> np.ndarray:
    return np.ascontiguousarray(rows, np.int64).view(f"V{8 * 12}").ravel()


class Participant(Worker):
    SHORT, MOST, BLOCK = 300_000, 1_200_000, 1500

    def begin(self, world, clock):
        self.rows, self.numbers = rows_of(world.tasks), np.random.default_rng(self.seed)
        self.turn, self.draws = 0, len(self.right)
        if self.without:
            self.table = Table(lang3.Listing(self.MOST, 10**10))
        else:
            place = self.memory and self.memory / "library.xz"
            self.texts = lzma.decompress(place.read_bytes()).decode().split("\n") if place and place.exists() else []
            if not self.texts:
                listing = lang3.Listing(self.SHORT, 10**10)
                self.texts = [listing.text(k) for k in range(listing.count)]
            self.table = Table(self.texts)
        self.settle()

    def settle(self):
        self.starts = sorted(self.right, key=lambda p: (-self.right[p], len(p)))[:12_000]
        self.known = Table(self.starts) if self.starts else None
        if len(self.right) >= 50 and not self.without:
            some = self.rng.sample(sorted(self.right), min(3000, len(self.right)))
            self.habits = Weights([t for _, t in templates(some, 40)], leaf=0.5).learned(Weights.counts(self.right), 60)
        else:
            self.habits = Weights(leaf=0.5)

    def grow(self, clock, seconds):
        """Draws programs and keeps each that makes a sequence the library does not have yet."""
        end = clock.used + seconds
        have, fresh = np.sort(marks(self.table.values)), {}
        while clock.used < end and len(self.texts) + len(fresh) < self.MOST:
            self.draws += 1
            texts, rows = draw_many(self.habits, 40_000, self.seeded(self.draws), 32)
            seen = marks(rows)
            spot = np.minimum(np.searchsorted(have, seen), len(have) - 1)
            for k in np.flatnonzero(have[spot] != seen):
                mark = seen[k].tobytes()
                if len(texts[k]) < len(fresh.get(mark, "x" * 99)):
                    fresh[mark] = texts[k]
        if fresh:
            self.texts += list(fresh.values())
            self.table = Table(self.texts)

    def round(self, world, tasks, number, clock):
        if number == 0:
            return self.see(0)
        some = np.arange(len(self.rows))
        if not self.exam:
            some = self.practice_rows()
        if self.known and self.turn < len(self.starts):
            values, name, a = self.known.values, self.starts.__getitem__, self.turn
        else:
            values, name = self.table.values, self.table.text
            a = self.turn - len(self.starts)
            if not self.exam:
                a = int(self.numbers.integers(0, max(1, self.table.count - self.BLOCK)))
            if a >= self.table.count:
                return tasks.draw(self.weights, 40_000_000, self.seeded(number))
        self.turn += self.BLOCK
        found, _ = self.table.join(self.rows[some], values[a : a + self.BLOCK], per_row=3)
        made = ((int(some[r]), Table.write(name(int(p) + a), int(k), self.table.text(int(q)))) for r, p, k, q in found)
        return [(row, text, -1, 1) for row, text in made if len(text) <= 120]

    def practice_rows(self) -> np.ndarray:
        """The sequences the next round of practice is spent on."""
        return self.numbers.choice(len(self.rows), min(3000, len(self.rows)), replace=False)

    def see(self, begin):
        found = self.table.look(self.rows)
        return [(k, self.table.text(e), -1, 0) for k, row in enumerate(found) for e in row if e >= begin]

    def learn(self, clock):
        self.settle()
        self.turn = 0
        if not self.without and not self.exam:
            self.grow(clock, clock.seconds * 0.03)

    def write_library(self, folder):
        (folder / "library.xz").write_bytes(lzma.compress("\n".join(self.texts).encode(), preset=2))

    def save(self, folder):
        if not self.without:
            self.write_library(folder)
        super().save(folder)
