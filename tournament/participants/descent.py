"""S3 Descent to the simpler: explains a sequence in two steps, going by way of the simplest remainder.

`repair` explains a sequence with one known program and one listed one. Here a known program is taken away from the
sequence in every way (sum, difference, product, quotient), the remainders that carry the fewest bits are kept, and
each of them is explained again by two programs. Growing simplicity is the guide where nothing fits yet. Accumulates:
which programs leave simple remainders that could be explained. Early sign of failure: remainders of learned programs
are explained no more often than those of the shortest ones. Without: the remainders are taken by chance.
"""

from __future__ import annotations

import numpy as np

from tournament import lang3
from tournament.workshop import FAILED, Table

from .common import Worker, rows_of

LIMIT = 2.0**60


def bits(rows: np.ndarray) -> np.ndarray:
    """What the terms carry, by the simplest of themselves and their first two differences."""
    made = []
    for k in range(3):
        made.append(np.log2(1 + np.abs(rows.astype(float))).sum(-1) + 4 * k)
        rows = np.diff(rows, axis=-1)
    return np.minimum(np.minimum(made[0], made[1]), made[2])


def remainders(rows: np.ndarray, parts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each row, part and kind of ``Table.KINDS`` the sequence q that is left; and where it exists."""
    t, p = rows[:, None, :], parts[None, :, :]
    a, b = t.astype(float), p.astype(float)
    made, fine = [], []
    for kind in range(5):
        rough = (a - b, b - a, None, a * b, a + b)[kind]
        if kind == 2:
            zero = np.broadcast_to(p == 0, np.broadcast_shapes(t.shape, p.shape))
            safe = np.where(p == 0, 1, p)
            made.append(t // safe)
            fine.append(~zero.any(-1) & (t % safe == 0).all(-1))
            continue
        ok = (np.abs(rough) < LIMIT).all(-1)
        if kind == 3:
            ok &= (p != 0).all(-1)
        with np.errstate(over="ignore"):
            made.append((t - p, p - t, None, t * p, t + p)[kind])
        fine.append(ok)
    return np.stack(made, 2), np.stack(fine, 2)


class Participant(Worker):
    TABLE, FIRST, KEPT, ROWS, BLOCK = 1_200_000, 250, 24, 250, 400

    def begin(self, world, clock):
        self.table = self.shared_table or Table(lang3.Listing(self.TABLE, 10**10))
        self.worth: dict[str, list[int]] = self.stored.get("worth", {})  # program taken away -> right, wrong
        self.rows, self.numbers = rows_of(world.tasks), np.random.default_rng(self.seed)
        self.order, self.turn, self.names = self.numbers.permutation(len(self.rows)), 0, {}
        self.settle()

    def settle(self):
        value = lambda p: -self.worth[p][0] / (3 + sum(self.worth[p]))  # noqa: E731
        good = sorted((p for p in self.worth if self.worth[p][0]), key=value)[: self.FIRST // 2]
        plain = [self.table.text(k) for k in range(60)]
        fresh = [p for p in sorted(self.right, key=lambda p: (-self.right[p], len(p))) if len(p) <= 30][:4000]
        self.pool = [p for p in dict.fromkeys([*good, *plain, *fresh])]
        self.sure = min(len(good) + len(plain), len(self.pool))
        self.known = Table(self.pool, 20_000)

    def round(self, world, tasks, number, clock):
        if number == 0:
            found = self.table.look(self.rows)
            return [(k, self.table.text(e), -1, 0) for k, r in enumerate(found) for e in r if e >= 0]
        if self.turn >= len(self.rows):
            self.turn = 0
            self.order = self.numbers.permutation(len(self.rows))
        some = self.order[self.turn : self.turn + self.ROWS]
        self.turn += self.ROWS
        rest = np.arange(self.sure, len(self.pool))
        extra = self.numbers.choice(rest, min(len(rest), self.FIRST - min(self.sure, self.FIRST)), replace=False)
        chosen = np.concatenate([np.arange(min(self.sure, self.FIRST)), extra]).astype(int)
        chosen = chosen[(self.known.values[chosen] != FAILED).all(1)]
        left, fine = remainders(self.rows[some], self.known.values[chosen])
        count = left.shape[1] * 5
        left, fine = left.reshape(len(some), count, 12), fine.reshape(len(some), count)
        level = self.numbers.random((len(some), count)) if self.without else bits(left)
        level = np.where(fine, level, np.inf)
        kept = np.argpartition(level, self.KEPT, axis=1)[:, : self.KEPT]
        row, col = np.repeat(np.arange(len(some)), self.KEPT), kept.ravel()
        good = np.isfinite(level[row, col])
        row, col = row[good], col[good]
        if len(row) == 0:
            return []
        middle = left[row, col]
        hits = []
        for r, found in enumerate(self.table.look(middle, 12, 2)):
            hits += [(r, self.table.text(e)) for e in found if e >= 0]
        a = int(abs(self.numbers.normal(0, 4000))) % (self.table.count - self.BLOCK)
        found, _ = self.table.join(middle, self.table.values[a : a + self.BLOCK], per_row=1)
        hits += [
            (int(r), Table.write(self.table.text(int(p) + a), int(k), self.table.text(int(q)))) for r, p, k, q in found
        ]
        made = []
        for r, inner in hits:
            part = self.pool[chosen[col[r] // 5]]
            text = Table.write(part, int(col[r] % 5), inner)
            if len(text) <= 120:
                self.names[text] = part
                made.append((int(some[row[r]]), text, -1, 2))
        return made

    def credit(self, hit, right):
        part = self.names.get(hit[1])
        if part is not None:
            self.worth.setdefault(part, [0, 0])[not right] += 1

    def learn(self, clock):
        self.settle()
        self.names = {}

    def keep(self):
        return {"worth": dict(sorted(self.worth.items(), key=lambda kv: -kv[1][0])[:20_000])}
