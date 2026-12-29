"""P13 Pruning by chance, leaning to the long: `orchard` that does not throw out all the long ones at once.

Dropping the longest of no use helped `blocks` at the full size and left `sequences` where it was. Taking every long
program out may take what sequences from outside the world need. Here any program of no use may go, the longer the
more likely (by the square of its length). Accumulates: what `seeker` accumulates. Early sign of failure: it ends
where `orchard` ends. Without: `seeker` with the full limit, which stops when full.
"""

from __future__ import annotations

from tournament.workshop import Table

from . import orchard


class Participant(orchard.Participant):
    def renew(self) -> int:
        if len(self.texts) < self.MOST * 0.98:
            return 0
        idle = [k for k in range(self.SHORT, len(self.texts)) if self.texts[k] not in self.fitted]
        idle = [k for k in idle if self.texts[k] not in self.right]
        key = {k: self.rng.random() ** (1 / len(self.texts[k]) ** 2) for k in idle}
        gone = set(sorted(idle, key=key.__getitem__, reverse=True)[: self.MOST // self.PART])
        self.texts = [t for k, t in enumerate(self.texts) if k not in gone]
        self.table = Table(self.texts)
        return len(gone)
