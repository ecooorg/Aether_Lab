"""P2 Breeding library: the library of `library`, which also takes in right programs joined with one another.

`library` fills its table by drawing programs from the habits of right ones. Here half of that time goes to children of
two right programs: one read at the places the other names, or both joined by arithmetic. A child stays when it makes a
sequence the library does not have yet. Accumulates: what `library` accumulates, and children of it, which become
parents in their turn. Early sign of failure: children explain no more unseen sequences than drawn programs do.
Without: `library` as it is, the whole time for drawing.
"""

from __future__ import annotations

import numpy as np

from tournament.workshop import FAILED, Table, put_free

from . import library
from .common import Worker

BATCH = 20_000


class Participant(library.Participant):
    def __init__(self, memory, seed, without=False, choice="own"):
        Worker.__init__(self, memory, seed, False, choice)  # `library` keeps its own mechanism in either arm
        self.off = without

    def child(self, parents: list[str]) -> str:
        first, second = self.rng.choice(parents), self.rng.choice(parents)
        if "K" in first and self.rng.random() < 0.5:
            return put_free(first, second)
        return first + second + self.rng.choice("DEFGH")

    def grow(self, clock, seconds):
        if self.off:
            return super().grow(clock, seconds)
        super().grow(clock, seconds / 2)
        parents = [p for p in sorted(self.right) if len(p) <= 60]
        if len(parents) < 50:
            return super().grow(clock, seconds / 2)
        end = clock.used + seconds / 2
        have, fresh = np.sort(library.marks(self.table.values)), {}
        while clock.used < end and len(self.texts) + len(fresh) < self.MOST:
            texts = [t for t in (self.child(parents) for _ in range(BATCH)) if len(t) <= 100]
            table = Table(texts, 20_000)
            rows = table.values[: len(texts)]
            seen = library.marks(rows)
            spot = np.minimum(np.searchsorted(have, seen), len(have) - 1)
            for k in np.flatnonzero((have[spot] != seen) & (rows != FAILED).all(1)):
                mark = seen[k].tobytes()
                if len(texts[k]) < len(fresh.get(mark, "x" * 999)):
                    fresh[mark] = texts[k]
        if fresh:
            self.texts += list(fresh.values())
            self.table = Table(self.texts)
