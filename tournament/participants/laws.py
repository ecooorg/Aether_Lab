"""T1 Conjecture and sceptic: laws that take a program apart, proposed by one side and attacked by the other.

A form G(x, y, h) says how a term follows from the one before (x), its place (y) and some simpler sequence h. The
proposer guesses an inverse H with H(x, y, G(x, y, h)) = h from a few points. The sceptic looks for a point where it
breaks and, if the law only needs a condition, narrows it. A surviving law turns any sequence t into a simpler one,
h; if
that is known, t is solved. Laws are applied to the results of laws, so knowledge composes.

Accumulates: laws with their scope and what they were good for. Choice of its own: which form to study next.
Early sign of failure: laws found in the second half of life solve nothing that earlier ones did not.
Without: no law is kept; sequences are only looked up in the table of short programs.
"""

from __future__ import annotations

import warnings

import numpy as np

from tournament import lang3
from tournament.workshop import FAILED, Table, number, put_free, spans

from .common import Worker, rows_of

BIG = 2.0**61
FEW, MANY = 24, 4000
NONE = np.iinfo(np.int64).min


def points(rng: np.random.Generator, count: int, wide: bool) -> np.ndarray:
    """Values for x, y, h: small ones for guessing, awkward ones for the sceptic."""
    if not wide:
        return np.stack([rng.integers(-9, 30, count), rng.integers(1, 12, count), rng.integers(-9, 30, count)])
    sizes = rng.choice([1, 3, 30, 1000, 10**6], (3, count))
    made = rng.integers(-sizes, sizes + 1)
    made[1] = rng.integers(1, 41, count)
    return made


def apply(op: str, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """One operation on whole columns; NONE where it fails."""
    bad = (a == NONE) | (b == NONE)
    if op in "GH":
        bad = bad | (b == 0)
        safe = np.where(bad, 1, b)
        with np.errstate(all="ignore"):
            made = np.where(bad, 0, a) // safe if op == "G" else np.where(bad, 0, a) % safe
    else:
        x, y = np.where(bad, 0, a), np.where(bad, 0, b)
        rough = {"D": np.add, "E": np.subtract, "F": np.multiply}[op](x.astype(float), y.astype(float))
        bad = bad | (np.abs(rough) > BIG)
        with np.errstate(all="ignore"):
            made = {"D": np.add, "E": np.subtract, "F": np.multiply}[op](x, y)
    return np.where(bad, NONE, made)


def run(text: str, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
    stack: list[np.ndarray] = []
    for c in text:
        if c in "ABC":
            stack.append(np.full(x.shape, "ABC".index(c), np.int64))
        elif c in "KLp":
            stack.append({"K": x, "L": y, "p": z}[c])
        else:
            b, a = stack.pop(), stack.pop()
            stack.append(apply(c, a, b))
    return stack[0]


def forms(longest: int, at: np.ndarray, most: int) -> list[tuple[str, np.ndarray]]:
    """Short expressions in x, y and p with different values at the points, shortest first."""
    by: dict[int, list[tuple[str, np.ndarray]]] = {1: []}
    seen, made = set(), []

    def enter(size: int, text: str, values: np.ndarray) -> None:
        mark = values.tobytes()
        if mark not in seen and (values != NONE).mean() > 0.4 and len(made) < most:
            seen.add(mark)
            by[size].append((text, values))
            made.append((text, values))

    for c in "ABCKLp":
        enter(1, c, run(c, *at))
    for size in range(3, longest + 1, 2):
        by[size] = []
        for left in range(1, size - 1, 2):
            for a, va in by[left]:
                for b, vb in by[size - 1 - left]:
                    for op in "DEFGH":
                        if not (op in "DF" and b > a):
                            enter(size, a + b + op, apply(op, va, vb))
    return made


class Participant(Worker):
    TABLE = 1_200_000
    BATCH = 6_000

    def begin(self, world, clock):
        self.table = self.shared_table or Table(lang3.Listing(self.TABLE, 10**10))
        self.laws: list[dict] = [] if self.without else self.stored.get("laws", [])
        self.studied: dict[str, int] = self.stored.get("studied", {})
        self.known = {law["g"] for law in self.laws}
        self.numbers = np.random.default_rng(self.seed)
        self.rows = rows_of(world.tasks)
        self.solved_rows: set[int] = set()
        if not self.exam and not self.without:
            near = points(np.random.default_rng(1), FEW, False)
            self.near = near
            self.g_forms = [(t, v) for t, v in forms(7, near, 60_000) if "p" in t and t != "p"]
            self.h_forms = forms(7, near, 25_000)
            self.queue = list(range(len(self.g_forms)))
        self.turn = 0

    # ---- the proposer and the sceptic
    def study(self, clock) -> None:
        """Takes the forms it expects most from; expectation follows what laws of the same operations were good for."""
        gain: dict[str, float] = {}
        for law in self.laws:
            for op in set(law["g"]) & set("DEFGHKL"):
                gain[op] = gain.get(op, 0) + law["used"]
        total = 1 + sum(gain.values())
        open_forms = [k for k in self.queue if self.g_forms[k][0] not in self.studied]
        if not open_forms:
            return
        if self.choice == "chance":
            chosen = self.rng.sample(open_forms, min(120, len(open_forms)))
        else:
            hope = {
                k: sum(gain.get(op, 0) / total for op in set(self.g_forms[k][0])) - 0.25 * len(self.g_forms[k][0])
                for k in open_forms
            }
            chosen = sorted(open_forms, key=lambda k: -hope[k])[:120]
        x, y, z = self.near
        for k in chosen:
            g, value = self.g_forms[k]
            self.studied[g] = 1
            if g in self.known:
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                law = self.invert(g, value, x, y, z)
            if law:
                self.laws.append(law)
                self.known.add(g)

    def invert(self, g: str, value: np.ndarray, x, y, z) -> dict | None:
        fine = value != NONE
        for h, _ in self.h_forms[:3000]:
            if "p" not in h:
                continue
            back = run(h, x, y, value)
            agree = (back == z) & fine
            if agree.sum() < max(6, 0.6 * fine.sum()):
                continue
            wide = points(self.numbers, MANY, True)  # the sceptic's points
            made = run(g, *wide)
            fine2 = made != NONE
            right = (run(h, wide[0], wide[1], made) == wide[2]) | ~fine2
            if right.all():
                return {"g": g, "h": h, "scope": "all", "used": 0}
            for name, where in (("x is not 0", wide[0] != 0), ("x and h above 0", (wide[0] > 0) & (wide[2] >= 0))):
                if where.sum() > 500 and right[where & fine2].all():
                    return {"g": g, "h": h, "scope": name, "used": 0}
        return None

    # ---- laws at work
    def round(self, world, tasks, number_, clock):
        hits = []
        if number_ == 0:
            hits += [
                (k, self.table.text(e), -1, 0)
                for k, row in enumerate(self.table.look(self.rows))
                for e in row
                if e >= 0
            ]
        if not self.exam and not self.without:
            self.study(clock)
        if self.without and number_ > 0:
            return tasks.draw(self.weights, 40_000_000, self.seeded(number_))
        if not self.laws:
            return hits
        order = sorted(range(len(self.laws)), key=lambda k: (-self.laws[k]["used"], len(self.laws[k]["g"])))
        if self.exam:
            size = 40
            chosen = order[self.turn : self.turn + size]
            self.turn += size
            if not chosen:
                return self.deeper(hits, order, number_)
            index = np.arange(len(self.rows))
        else:
            chosen = order[:15] + self.rng.sample(order, min(25, len(order)))
            index = self.numbers.choice(len(self.rows), min(self.BATCH, len(self.rows)), replace=False)
        self.reduce(index, self.rows[index], 12, chosen, order[:12], hits, clock)
        return hits

    def deeper(self, hits, order, number_):
        """In an exam, once every law was tried: pairs of the most useful laws on all sequences."""
        k = number_ % max(1, len(order))
        self.reduce(np.arange(len(self.rows)), self.rows, 12, [order[k]], order[:60], hits, None)
        return hits

    def reduce(self, index, rows, terms, laws, second, hits, clock) -> None:
        for k in laws:
            law = self.laws[k]
            less = self.simpler(rows, terms, law)
            self.note(index, rows, less, terms - 1, (k,), hits)
            if clock is not None and clock.left < clock.seconds * 0.1:
                return
            keep = np.flatnonzero((less[:, : terms - 1] != FAILED).all(1))
            if len(keep) == 0:
                continue
            for j in second:
                again = self.simpler(less[keep], terms - 1, self.laws[j])
                self.note(index[keep], rows[keep], again, terms - 2, (k, j), hits, less[keep])

    @staticmethod
    def simpler(rows: np.ndarray, terms: int, law: dict) -> np.ndarray:
        """h(1), h(2), ... for t(n) = G(t(n-1), n, h(n)), checked by putting it back."""
        before, now = rows[:, : terms - 1], rows[:, 1:terms]
        place = np.broadcast_to(np.arange(1, terms), before.shape)
        out = np.full((len(rows), 12), FAILED, np.int64)
        h = run(law["h"], before, place, now)
        good = (run(law["g"], before, place, h) == now) & (h != NONE)
        out[:, : terms - 1] = np.where(good, h, FAILED)
        return out

    def note(self, index, rows, less, terms, laws, hits, middle=None) -> None:
        found = self.table.look(less, terms, 2)
        for r in np.flatnonzero(found[:, 0] >= 0):
            for e in found[r]:
                if e < 0:
                    continue
                text = self.table.text(e)  # the simplest sequence; its place 0 is place 1 of the one above
                if len(laws) == 2:
                    text = self.build(self.laws[laws[1]]["g"], text, int(middle[r][0]))
                    if text is None:
                        continue
                text = self.build(self.laws[laws[0]]["g"], text, int(rows[r][0]))
                if text and len(text) <= 120:
                    hits.append((int(index[r]), text, laws[0], laws[1] if len(laws) == 2 else -1))

    @staticmethod
    def build(g: str, inner: str, first: int) -> str | None:
        """t as a loop: x is the term before, y the place, h(n) the inner program at n - 1."""
        if len(inner) > 80 or abs(first) > 10**9:
            return None
        return g.replace("p", put_free(inner, "LBE")) + "K" + number(first) + "J"

    def credit(self, hit, right):
        if hit[2] >= 0:
            for k in {hit[2], hit[3]} - {-1}:
                self.laws[k]["used"] += 1 if right else 0

    def learn(self, clock):
        if len(self.laws) > 3000:
            self.laws.sort(key=lambda law: (-law["used"], len(law["g"])))
            self.laws = self.laws[:2000]

    def keep(self):
        return {"laws": [] if self.without else self.laws, "studied": self.studied}

    def ideas(self):
        """Laws as sequences of their own: the form at work on the places themselves."""
        made = [law["g"].replace("p", "L") + "KBJ" for law in sorted(self.laws, key=lambda law: -law["used"])]
        return [t for t in made if lang3.valid(t) and spans(t)][:200]
