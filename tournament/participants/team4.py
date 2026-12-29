"""C4 One goal for the team: `team3` in which `descent` practises on the goal of the member that sets goals.

In `team3` only one member in six followed the goal and nothing changed. Here `descent` works through the sequences of
the goal's group first. Accumulates: what `team3` accumulates. Early sign of failure: `descent` brings less than it did
and gets little time. Without: `team2` as it is.
"""

from __future__ import annotations

import numpy as np

from . import team3


class Participant(team3.Participant):
    def begin(self, world, clock):
        super().begin(world, clock)
        self.aimed = None

    def exchange(self, member):
        super().exchange(member)
        if self.off or self.without or self.exam or member is not self.members["library"]:
            return
        goal, follower = member.goal, self.members["descent"]
        if not goal or goal["group"] == self.aimed:
            return
        self.aimed = goal["group"]
        order = follower.numbers.permutation(len(follower.rows))
        mine = member.group[order] == self.aimed
        follower.order, follower.turn = np.concatenate([order[mine], order[~mine]]), 0
