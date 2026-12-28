"""S7 Two solutions for a sequence: beside the first right program also a shorter and a quicker one.

QSynt keeps the smallest and the fastest program of every sequence and learns from both. Here `repair` does the same:
when practice comes again upon a solved sequence, another program that gives the same 15 terms and is shorter, or
needs far fewer steps, is kept as a starting point too. Accumulates: what `repair` accumulates, with more than one way
to see a sequence. Early sign of failure: second solutions repair nothing that the first did not. Without: `repair` as
it was.
"""

from __future__ import annotations

import ctypes

from tournament import lang3

from . import repair


def cost(program: str) -> int:
    out = (ctypes.c_int64 * 12)()
    return lang3.library().run3(lang3._code(program), len(program), 12, 50_000, out)


class Participant(repair.Participant):
    def begin(self, world, clock):
        self.without = False  # `repair` keeps its own mechanism in either arm
        self.solved: dict[int, tuple[list, str, int]] = {}  # sequence -> its terms, shortest program, fewest steps
        self.second = 0
        super().begin(world, clock)

    def harvest(self, world, tasks, hits, done, credit=None):
        hits = list(hits)
        if not self.off:
            for hit in hits:
                if hit[0] in self.solved:
                    self.compare(hit[0], hit[1])
        return super().harvest(world, tasks, hits, done, credit)

    def compare(self, row, program):
        terms, short, steps = self.solved[row]
        if program in self.right or len(program) > 45:
            return
        shorter, need = len(program) < len(short), cost(program)
        if (shorter or need < 0.6 * steps) and lang3.values(program, 15, 50_000) == terms:
            self.solved[row] = (terms, program if shorter else short, min(steps, need))
            self.right[program] = 1
            self.second += 1

    def credit(self, hit, right):
        super().credit(hit, right)
        if right and not self.off:
            self.solved[hit[0]] = (lang3.values(hit[1], 15, 50_000), hit[1], cost(hit[1]))

    def keep(self):
        return {**super().keep(), "second": self.second}
