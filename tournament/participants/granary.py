"""P18 The big base: `library` with more ready programs; this one holds 1.2 million and is the measure for the others.

The Owner's idea of 2026-12-29: keep ready solutions for as many situations as can be kept. Three sizes (`granary`,
`granary3`, `granary5`) differ in nothing else: half of the base starts as the shortest programs, the rest is drawn from
the habits of right programs, with a fifth of each sitting's learning time. Accumulates: the base. Early sign of
failure: a base several times larger explains hardly more unseen sequences. Without: the shortest programs only.
"""

from __future__ import annotations

from . import library


class Participant(library.Participant):
    SHORT, MOST, SHARE = 600_000, 1_200_000, 0.2

    def learn(self, clock):
        self.settle()
        self.turn = 0
        if not self.without and not self.exam:
            self.grow(clock, clock.seconds * self.SHARE)
