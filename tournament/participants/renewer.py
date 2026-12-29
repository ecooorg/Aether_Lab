"""P8 A library that renews itself: `library` that, once full, throws out what was of no use and keeps growing.

In the relay every library reached its size limit within the first link and stopped growing, and the exams went flat.
Here a full library drops a tenth of its drawn programs before it grows again: programs that fit no practice sequence
and were never right. The shortest programs it began with stay. The limit is half that of `library`, so that a life is
long enough to reach it. Accumulates: what `library` accumulates. Early sign of failure: what comes in is no better
than what went out. Without: the same small library, which stops at its limit.
"""

from __future__ import annotations

from tournament.workshop import Table

from . import library
from .common import Worker


class Participant(library.Participant):
    MOST = 600_000
    PART = 10  # a full library drops one in so many

    def __init__(self, memory, seed, without=False, choice="own"):
        Worker.__init__(self, memory, seed, False, choice)  # `library` keeps its own mechanism in either arm
        self.off = without
        self.fitted: set[str] = set()

    def see(self, begin):
        hits = super().see(begin)
        self.fitted.update(hit[1] for hit in hits)
        return hits

    def renew(self) -> int:
        """Makes room in a full library; says how many programs left."""
        if len(self.texts) < self.MOST * 0.98:
            return 0
        idle = [k for k in range(self.SHORT, len(self.texts)) if self.texts[k] not in self.fitted]
        idle = [k for k in idle if self.texts[k] not in self.right]
        gone = set(self.rng.sample(idle, min(len(idle), self.MOST // self.PART)))
        self.texts = [t for k, t in enumerate(self.texts) if k not in gone]
        self.table = Table(self.texts)
        return len(gone)

    def learn(self, clock):
        if not self.off and not self.exam:
            self.see(0)  # what fits now, with all of the library
            self.renew()
        super().learn(clock)
