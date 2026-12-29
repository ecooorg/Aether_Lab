"""C3 The team with goals: `team2` in which the member that keeps the library sets goals of its own, as `seeker` does.

Everything else is `team2` with sharing on. Accumulates: what `team2` accumulates, and the goals of one member. Early
sign of failure: the member with goals brings less than the plain library did and gets little time. Without: `team2`
as it is.
"""

from __future__ import annotations

from . import library, seeker, team2
from .common import Worker


class Participant(team2.Participant):
    AIM = seeker.Participant

    def __init__(self, memory, seed, without=False, choice="own"):
        Worker.__init__(self, memory, seed, False, choice)  # sharing is on in either arm
        self.off = without
        self.MEMBERS = {**team2.Participant.MEMBERS, "library": library.Participant if without else self.AIM}
