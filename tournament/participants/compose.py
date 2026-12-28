"""P1 Composition: a right program is read at the places another program names, ``t(n) = f(g(n))``.

The tables of the others join programs by arithmetic only, so a program inside another one is beyond them. Here every
outer program is computed once at many places, and composing it with an inner one is only reading. Accumulates: right
programs, which serve again as outer and as inner parts, so that compositions build on compositions, and what each part
was good for. Early sign of failure: learned parts explain no more unseen sequences than the shortest programs do.
Without: the same composing with the shortest programs alone; nothing learned is used.
"""

from __future__ import annotations

import numpy as np

from tournament import lang3
from tournament.workshop import FAILED, Table, put_free

from .common import STEPS, Worker, rows_of

PLACES = 160  # an outer program is computed this far; an inner program has to stay below


def marks(rows: np.ndarray) -> np.ndarray:
    """One number for twelve terms, to be checked against the terms themselves."""
    with np.errstate(over="ignore"):
        made = np.zeros(rows.shape[:-1], np.int64)
        for k in range(12):
            made = made * 1_000_003 + rows[..., k]
    return made


class Participant(Worker):
    TABLE, OUTERS, INNERS, BLOCK = 1_200_000, 40_000, 1500, 200

    def begin(self, world, clock):
        self.table = self.shared_table or Table(lang3.Listing(self.TABLE, 10**10))
        self.worth: dict[str, list[int]] = self.stored.get("worth", {})  # part -> right, wrong
        self.rows = rows_of(world.tasks)
        order = np.argsort(marks(self.rows), kind="stable")
        self.order, self.sorted = order, marks(self.rows)[order]
        self.read: dict[str, np.ndarray] = {}
        self.names: dict[str, tuple[str, str]] = {}
        self.turn = 0
        self.settle()

    def settle(self):
        """Parts in the order of what they were good for: what was right before what is merely short."""
        value = lambda p: (-(self.worth.get(p, (0, 0))[0] + 1) / (sum(self.worth.get(p, (0, 0))) + 8), len(p))  # noqa: E731
        learned = [] if self.without else sorted((p for p in self.right if len(p) <= 60), key=value)
        short = [self.table.text(k) for k in range(min(self.table.count, self.OUTERS))]
        self.outers = [p for p in dict.fromkeys([*learned, *short]) if "K" in p][: self.OUTERS]
        seen, self.inners, places = set(), [], []
        for p in dict.fromkeys([*learned[: self.INNERS], *short]):
            at = self.values(p, 12, 2000)
            key = at.tobytes()
            if key in seen or not ((at >= 0) & (at < PLACES)).all() or len(set(at.tolist())) < 3:
                continue
            seen.add(key)
            if (at == np.arange(12)).all():
                continue  # reading at n itself composes nothing
            self.inners.append(p)
            places.append(at)
            if len(self.inners) >= self.INNERS:
                break
        self.places = np.array(places, np.int64).reshape(-1, 12)

    @staticmethod
    def values(program: str, count: int, steps: int) -> np.ndarray:
        made = lang3.values(program, count, steps)
        return np.array([FAILED if v is None else v for v in made], np.int64)

    def round(self, world, tasks, number, clock):
        if number == 0:
            found = self.table.look(self.rows)
            return [(k, self.table.text(e), -1, 0) for k, r in enumerate(found) for e in r if e >= 0]
        if self.turn >= len(self.outers):
            if self.exam:
                return tasks.draw(self.weights, STEPS, self.seeded(number))
            self.turn = 0
        some = self.outers[self.turn : self.turn + self.BLOCK]
        self.turn += self.BLOCK
        for p in some:
            if p not in self.read:
                self.read[p] = self.values(p, PLACES, 1500)
        if not len(self.inners):
            return []
        far = np.stack([self.read[p] for p in some])
        made = []
        for a in range(0, len(self.inners), 250):
            at = self.places[a : a + 250]
            got = far[:, at]  # outer, inner, term
            key = marks(got)
            spot = np.minimum(np.searchsorted(self.sorted, key), len(self.sorted) - 1)
            for o, i in zip(*np.nonzero(self.sorted[spot] == key), strict=True):
                terms = got[o, i]
                k = int(spot[o, i])
                while k < len(self.sorted) and self.sorted[k] == key[o, i]:
                    row = int(self.order[k])
                    k += 1
                    if (terms == self.rows[row]).all() and (terms != FAILED).all():
                        outer, inner = some[o], self.inners[a + i]
                        text = put_free(outer, inner)
                        if len(text) <= 120:
                            self.names[text] = (outer, inner)
                            made.append((row, text, -1, 3))
            if clock.left < clock.seconds * 0.1:
                break
        return made

    def credit(self, hit, right):
        for part in self.names.get(hit[1], ()):
            self.worth.setdefault(part, [0, 0])[not right] += 1

    def learn(self, clock):
        self.settle()
        self.turn = 0
        self.names = {}

    def keep(self):
        best = sorted(self.worth.items(), key=lambda kv: -kv[1][0])[:30_000]
        return {"worth": {} if self.without else dict(best)}
