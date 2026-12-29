"""P15 Knowing by nearest kin: `knower` whose forecast asks how it fared with the most similar sequences it examined.

`knower` draws one straight line through all its cases. Here the forecast for a sequence is the share it solved among
the cases of its own exams that look most like it, with the line only to break ties. Accumulates: what `knower`
accumulates. Early sign of failure: kin in the look of the terms are no kin in difficulty. Without: `knower` as it is.
"""

from __future__ import annotations

import numpy as np

from . import knower

NEAR = 60


class Participant(knower.Participant):
    def __init__(self, memory, seed, without=False, choice="own"):
        super().__init__(memory, seed, False, choice)
        self.plain = without

    def forecast(self, tasks):
        line = super().forecast(tasks)
        if self.plain or len(self.seen) < 200:
            return line
        cases = np.array(self.seen, np.float32)
        x, y = cases[:, :-1], cases[:, -1]
        middle, wide = x.mean(0), x.std(0) + 1e-6
        x, q = (x - middle) / wide, (knower.sights(tasks).astype(np.float32) - middle) / wide
        far = (q * q).sum(1)[:, None] + (x * x).sum(1)[None, :] - 2 * q @ x.T
        near = min(NEAR, len(y))
        kin = np.argpartition(far, near - 1, axis=1)[:, :near]
        weight = 1 / (1 + np.sqrt(np.maximum(np.take_along_axis(far, kin, 1), 0)))
        share = (y[kin] * weight).sum(1) / weight.sum(1)
        return {t.id: float(s) + 1e-4 * float(np.tanh(line[t.id])) for t, s in zip(tasks, share, strict=True)}
