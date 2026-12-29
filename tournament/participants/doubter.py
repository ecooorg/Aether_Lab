"""P17 Knowing when it is right: `library` that claims an answer by what its other programs say about the next terms.

The second side of knowing what it can is knowing which of its answers to trust. `library` judges by the length of the
program and the questions asked. Here it also counts how many different programs that fit the shown terms go on as
the chosen one does and how many go on otherwise, and learns from its own exams what these counts are worth.
Accumulates: what `library` accumulates and the cases of its exams. Early sign of failure: the programs that fit are
too few to disagree. Without: `library` as it is.
"""

from __future__ import annotations

import math

import numpy as np

from tournament import lang3

from . import knower, library
from .common import Worker, sight


def counts(agree: int, against: int) -> list[float]:
    return [math.log1p(agree), math.log1p(against), float(against == 0), float(agree > 1)]


class Participant(library.Participant):
    def __init__(self, memory, seed, without=False, choice="own"):
        Worker.__init__(self, memory, seed, False, choice)
        self.off = self.plain = without  # the exam it gives itself is taken by the same arm

    def choose(self, world, task, programs, per_term: int = 50_000):
        programs = list(programs)
        made = super().choose(world, task, programs, per_term)
        if made is None or self.plain:
            return made
        best, bucket = made
        ahead = lang3.values(best, 15, per_term)[12:]
        others = [p for p in sorted(set(programs), key=lambda p: (len(p), p))[:24] if len(p) <= lang3.MOST_LETTERS]
        seen = [lang3.values(p, 15, per_term) for p in others]
        fitting = [v[12:] for v in seen if None not in v[:12] and tuple(v[:12]) == task.terms]
        agree = sum(v == ahead for v in fitting)
        return best, f"{bucket}:{agree}:{len(fitting) - agree}"

    def trust(self, bucket: str) -> float:
        if self.plain:
            return super().trust(bucket)
        _, asked, size, bits, agree, against = map(int, bucket.split(":"))
        cases = [c for c in self.cases if len(c) == 6]  # asked, length, bits, agreeing, against, right
        if len(cases) < 100:
            kept, self.cases = self.cases, []  # the common judgement does not read the longer cases
            value = super().trust(":".join(bucket.split(":")[:4]))
            self.cases = kept
            return value
        if self.scale is None:
            x = np.array([[*sight(*c[:3]), *counts(c[3], c[4])] for c in cases])
            self.scale = knower.fitted(x, np.array([c[5] for c in cases], float))
        value = float(self.scale @ np.array([*sight(asked, size, bits), *counts(agree, against)]))
        return 1 / (1 + math.exp(-max(-30.0, min(30.0, value))))
