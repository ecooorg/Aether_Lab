"""P9 Pruning the longest: `renewer` that, when full, drops the longest of the programs of no use, not any of them.

`renewer` dropped at random and helped in one world only. A long program that fits nothing is the least likely to
serve later, so the longest go first. Accumulates: what `library` accumulates. Early sign of failure: the library holds
only short programs and stops finding long ones. Without: the same small library, which stops at its limit.
"""

from __future__ import annotations

from tournament.workshop import Table

from . import renewer


class Participant(renewer.Participant):
    def renew(self) -> int:
        if len(self.texts) < self.MOST * 0.98:
            return 0
        idle = [k for k in range(self.SHORT, len(self.texts)) if self.texts[k] not in self.fitted]
        idle = [k for k in idle if self.texts[k] not in self.right]
        gone = set(sorted(idle, key=lambda k: -len(self.texts[k]))[: self.MOST // self.PART])
        self.texts = [t for k, t in enumerate(self.texts) if k not in gone]
        self.table = Table(self.texts)
        return len(gone)
