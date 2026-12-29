"""P16 Knowing by relatives: `knower` that looks whether programs it has already make something close.

Before saying whether it can solve a sequence, it looks up cheaply whether a program it knows gives the first 10, 11
or all 12 terms, or gives the differences, the sums or the tail of the sequence. These answers join what `knower` sees.
Accumulates: what `knower` accumulates. Early sign of failure: what is nearly known is no easier. Without: `knower`.
"""

from __future__ import annotations

import numpy as np

from tournament import lang3
from tournament.workshop import Table

from . import knower
from .common import Worker, rows_of

SHORT = 60_000  # programs looked through besides its own right ones


def related(table: Table, rows: np.ndarray) -> np.ndarray:
    """One column of yes or no for each way a known program may come close to a row."""
    with np.errstate(all="ignore"):
        step = np.diff(rows, axis=1)
        views = [(rows, k) for k in (10, 11, 12)]  # the table finds by no fewer than 10 terms
        for made in (step, np.diff(step, axis=1), np.cumsum(rows, axis=1), rows[:, 1:]):
            full = np.zeros_like(rows)
            full[:, : made.shape[1]] = made
            views.append((full, made.shape[1]))
    return np.stack([(table.look(view, terms, 1)[:, 0] >= 0) for view, terms in views], 1).astype(float)


class Participant(knower.Participant):
    SHORT_LIST = SHORT

    def __init__(self, memory, seed, without=False, choice="own"):
        super().__init__(memory, seed, False, choice)
        self.plain = without

    def close(self, tasks) -> np.ndarray:
        listing = lang3.Listing(self.SHORT_LIST, 10**10)
        texts = [listing.text(k) for k in range(listing.count)]
        texts += sorted(self.right, key=lambda p: (-self.right[p], len(p)))[: Worker.KEEP]
        return np.concatenate([knower.sights(tasks), related(Table(texts), rows_of(tasks))], 1)

    def examined(self, tasks, solved):
        if self.plain:
            return super().examined(tasks, solved)
        if not tasks:
            return
        made = np.round(self.close(tasks), 3).tolist()
        rows = [[*row, int(t.id in solved)] for row, t in zip(made, tasks, strict=True)]
        self.seen = (self.seen + rows)[-knower.CASES :]

    def forecast(self, tasks):
        model = self.stored.get("model")
        if self.plain or not model:
            return super().forecast(tasks)
        value = self.close(tasks) @ np.array(model)
        return {t.id: float(v) for t, v in zip(tasks, value, strict=True)}
