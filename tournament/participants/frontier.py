"""P14 Goals at the edge of what it can: `aimer` that aims where its forecast of itself is least sure.

Aiming where it believed most in itself (`aimer`) and leaving what it believed least in (`sifter`) both failed to
count. What it believes it surely can or surely cannot teaches little, so goals go to the group whose unsolved
sequences lie nearest to even odds, and the goal half of a round is drawn mostly from those. Accumulates: what `aimer`
accumulates. Early sign of failure: the model is so poor that the edge is chance. Without: `seeker` as it is.
"""

from __future__ import annotations

import numpy as np

from . import aimer


class Participant(aimer.Participant):
    def edge(self) -> np.ndarray:
        return self.belief_in * (1 - self.belief_in)

    def pick_group(self, allowed: np.ndarray, open_: np.ndarray) -> int:
        if self.off or self.belief_in is None:
            return super().pick_group(allowed, open_)
        groups = len(self.record)
        total = np.bincount(self.group[open_], weights=self.edge()[open_], minlength=groups)
        left = np.bincount(self.group[open_], minlength=groups)
        return int(allowed[np.argmax(total[allowed] / np.maximum(left[allowed], 1))])

    def goal_rows(self, mine: np.ndarray, count: int) -> np.ndarray:
        if self.off or self.belief_in is None or len(mine) <= count:
            return super().goal_rows(mine, count)
        weight = self.edge()[mine] + 1e-9
        return self.numbers.choice(mine, count, replace=False, p=weight / weight.sum())
