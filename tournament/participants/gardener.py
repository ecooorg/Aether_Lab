"""P10 Goals with pruning: `seeker` whose full library drops the longest of no use and grows again, as `pruner` does.

The relay of `seeker` stopped rising when its library reached the size limit, and pruning let a limited library keep
rising. This joins the two. The limit is half that of `library`, so that a life is long enough to reach it. Accumulates:
what `seeker` accumulates. Early sign of failure: goals end only by giving up. Without: the same agent with the same
limit, which stops when full.
"""

from __future__ import annotations

from . import pruner, seeker


class Participant(seeker.Participant):
    MOST, PART = pruner.Participant.MOST, pruner.Participant.PART
    renew = pruner.Participant.renew

    def __init__(self, memory, seed, without=False, choice="own"):
        super().__init__(memory, seed, False, choice)  # both arms keep goals
        self.off = without
        self.fitted: set[str] = set()

    def see(self, begin):
        hits = super().see(begin)
        self.fitted.update(hit[1] for hit in hits)
        return hits

    def learn(self, clock):
        if not self.off and not self.exam:
            self.see(0)  # what fits now, with all of the library
            self.renew()
        super().learn(clock)
