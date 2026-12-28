"""T2 Rules that spare work: learns which shapes of programs never compute anything new and leaves them out.

While short programs are listed, every shape (operation, kinds of its parts, which parts are equal) is counted. A shape
that gave nothing new in all its cases, at least six or twelve, becomes a rule; longer programs of that shape are not
even built. These rules are tested, not proven: no proof is attempted, which is weaker than the idea it stands for.

Accumulates: rules, and the list of programs that are left, which later parts of life go on extending.
Early sign of failure: the list of a later part reaches no longer programs than plain listing in the same time.
Without: the same list, no rules.
"""

from __future__ import annotations

import lzma

import numpy as np

from tournament import lang3
from tournament.workshop import Table, lib, ptr

from .common import Worker, rows_of


class View(lang3.Listing):
    """A list owned by the rules, seen through the usual methods."""

    def __init__(self, at: int) -> None:  # the usual one would build a new list
        self._at = at
        self.count = lang3.library().list_count(at)

    def __del__(self) -> None:
        pass


class Participant(Worker):
    MOST = 10_000_000  # what fits into memory and into 20 MiB on disk
    LEARN = 7  # lengths up to here are listed in full

    def begin(self, world, clock):
        self.z = lib().rules_new(self.MOST, 0 if self.without else self.LEARN)
        if self.memory and (self.memory / "list.xz").exists():
            data = np.frombuffer(lzma.decompress((self.memory / "list.xz").read_bytes()), np.int32)
            n, length = int(data[0]), int(data[1])
            place = int(np.frombuffer(data[2:4].tobytes(), np.int64)[0])
            begin, rest = data[4:44].copy(), data[44:]
            op, kids = rest[:n].copy(), np.ascontiguousarray(rest[n : 6 * n].reshape(5, n).T).copy()
            shapes = self.stored["shapes"]
            key, seen = np.array(shapes[0], np.uint64), np.array(shapes[1], np.int32)
            lib().shapes_put(self.z, ptr(key), ptr(seen), len(key))
            lib().rules_load(self.z, ptr(op), ptr(kids), n, ptr(begin), length, place)
        self.rows, self.parts, self.last = rows_of(world.tasks), 0, 0
        self.table = None

    def __del__(self):
        if getattr(self, "z", None):
            lib().rules_free(self.z)

    def round(self, world, tasks, number, clock):
        if not self.exam:
            before = lang3.library().list_count(lib().rules_list(self.z))
            self.length = lib().rules_run(self.z, 1_200_000_000, 30)
            view = View(lib().rules_list(self.z))
            if view.count == before:  # the list is full: practise with it as in an exam
                return self.combine(view, some=True)
            found = view.look(self.rows, 3)
            return [(k, view.text(e), -1, 0) for k, row in enumerate(found) for e in row if e >= before]
        if self.table is None:
            if not self.memory:
                lib().rules_run(self.z, int(clock.seconds * 25_000_000), 30)
            self.view = View(lib().rules_list(self.z))
            self.table = Table(self.view)
            return [
                (k, self.view.text(e), -1, 0) for k, r in enumerate(self.table.look(self.rows)) for e in r if e >= 0
            ]
        return self.combine(self.view, some=False)

    def combine(self, view, some):
        """Two listed programs and one operation; in practice on a sample of sequences and with any part of the list."""
        if self.table is None:
            self.view, self.table = view, Table(view)
        index, a = np.arange(len(self.rows)), self.parts
        if some:
            index = np.random.default_rng(self.seeded(a)).choice(
                len(self.rows), min(3000, len(self.rows)), replace=False
            )
        self.parts = (a + 4000) % max(1, self.table.count - 4000)
        found, _ = self.table.join(self.rows[index], self.table.values[a : a + 4000], per_row=2)
        return [
            (int(index[r]), Table.write(view.text(int(p) + a), int(k), view.text(int(q))), -1, 1)
            for r, p, k, q in found
        ]

    def save(self, folder):
        view = lib().rules_list(self.z)
        n = lang3.library().list_count(view)
        facts, begin = np.zeros(5, np.int64), np.zeros(40, np.int32)
        lib().rules_facts(self.z, ptr(facts))
        lib().rules_from(self.z, ptr(begin))
        op, kids = np.empty(n, np.int32), np.empty(5 * n, np.int32)
        lib().rules_nodes(self.z, ptr(op), ptr(kids))
        head = np.concatenate([np.array([n, facts[3]], np.int32), np.frombuffer(facts[2:3].tobytes(), np.int32), begin])
        body = np.concatenate([head, op, kids.reshape(n, 5).T.ravel()])
        (folder / "list.xz").write_bytes(lzma.compress(body.tobytes(), preset=1))
        key, seen = np.zeros(400_000, np.uint64), np.zeros(400_000, np.int32)
        m = lib().shapes_get(self.z, ptr(key), ptr(seen), len(key))
        self.shapes = [[], []] if self.without else [key[:m].tolist(), seen[:m].tolist()]
        self.facts = {"tried": int(facts[0]), "spared": int(facts[1]), "length": int(facts[3]), "rules": m, "listed": n}
        super().save(folder)

    def keep(self):
        return {"shapes": self.shapes, "facts": self.facts}
