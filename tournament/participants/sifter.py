"""P7 Leaving the hopeless: `seeker` that uses the model of itself to drop what it takes to be out of reach.

It learns the model like `aimer`, but keeps choosing goals by its record. The third of the unsolved sequences it
believes in least gets no practice. Accumulates: what `seeker` accumulates, the cases of its exams and the model. Early
sign of failure: what was dropped early stays dropped although the agent has grown. Without: `seeker` as it is.
"""

from __future__ import annotations

import numpy as np

from . import aimer, seeker

LEFT_OUT = 1 / 3


class Participant(aimer.Participant):
    pick_group = seeker.Participant.pick_group
    goal_rows = seeker.Participant.goal_rows

    def open_rows(self) -> np.ndarray:
        open_ = super().open_rows()
        if self.off or self.belief_in is None or len(open_) < 3:
            return open_
        value = self.belief_in[open_]
        return open_[value > np.quantile(value, LEFT_OUT)]
