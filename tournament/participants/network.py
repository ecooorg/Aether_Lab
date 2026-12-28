"""T4 A small quick network that looks at a sequence and says which operations to try where.

Every program drawn is a right answer for its own sequence, so practice for the network never runs out. It is trained
again and again during life, on its own draws and on right programs of real sequences.
Accumulates: about 170,000 weights. Early sign of failure: the share of draws that hit does not rise from part to part.
Without: the network is not asked; the habits of all right programs are used for every sequence alike.
"""

from __future__ import annotations

import base64

import numpy as np

from tournament import lang3
from tournament.workshop import CONTEXTS, OPS, Weights, draw_many

from .common import STEPS, Worker, rows_of

HIDDEN = 144


def look(rows: np.ndarray) -> np.ndarray:
    """What the network sees of 12 terms: sizes, signs, remainders, differences and quotients."""
    x = rows.astype(float)
    size = np.sign(x) * np.log2(1 + np.abs(x))
    step = np.diff(x, axis=1)
    small = np.sign(step) * np.log2(1 + np.abs(step))
    with np.errstate(all="ignore"):
        ratio = np.clip(np.nan_to_num(x[:, 1:] / np.where(x[:, :-1] == 0, 1, x[:, :-1])), -8, 8)
    return np.concatenate(
        [
            size / 20,
            np.clip(size, -3, 3) / 3,
            small / 20,
            np.clip(small, -3, 3) / 3,
            ratio / 4,
            rows % 2,
            (rows % 3 == 0),
            (rows % 3 == 1),
            np.ones((len(rows), 1)),
        ],
        1,
    ).astype(np.float32)


class Participant(Worker):
    def begin(self, world, clock):
        self.numbers = np.random.default_rng(self.seed)
        self.rows = rows_of(world.tasks)
        self.sight = look(self.rows)
        shape = [(self.sight.shape[1], HIDDEN), (HIDDEN, CONTEXTS * OPS)]
        if "net" in self.stored:
            flat = np.frombuffer(base64.b64decode(self.stored["net"]), np.float16).astype(np.float32)
            cut = shape[0][0] * shape[0][1]
            self.net = [flat[:cut].reshape(shape[0]).copy(), flat[cut:].reshape(shape[1]).copy()]
        else:
            start = np.random.default_rng(5)
            self.net = [start.normal(0, 0.12, shape[0]).astype(np.float32), np.zeros(shape[1], np.float32)]
        self.speed = [np.zeros_like(w) for w in self.net]
        self.square = [np.zeros_like(w) for w in self.net]
        self.ticks = 0
        self.settle()

    def settle(self):
        base = Weights(leaf=0.5)
        self.weights = base.learned(Weights.counts(self.right), 60.0) if self.right else base
        self.base = np.log(self.weights.table[:, :OPS] / self.weights.table[:, :OPS].sum(1, keepdims=True) + 1e-9)

    def tables(self, sight: np.ndarray) -> np.ndarray:
        """Probabilities: habits, corrected by the network for each sequence."""
        out = (np.maximum(sight @ self.net[0], 0) @ self.net[1]).reshape(-1, CONTEXTS, OPS) + self.base.astype(
            np.float32
        )
        out = np.exp(out - out.max(2, keepdims=True))
        return out / out.sum(2, keepdims=True)

    def seen(self, sight: np.ndarray) -> np.ndarray:
        return sight

    def train(self, programs, values, seconds: float, clock) -> None:
        keep = np.abs(values).max(1) < 2**50
        programs, values = [p for p, k in zip(programs, keep, strict=True) if k], values[keep]
        if len(programs) < 64:
            return
        counts = np.stack([Weights.counts([p])[:, :OPS] for p in programs]).astype(np.float32)
        counts[:, -1] = 0
        sight, end = self.seen(look(values)), clock.used + seconds
        while clock.used < end:
            pick = self.numbers.integers(0, len(programs), 128)
            x, c = sight[pick], counts[pick]
            first = x @ self.net[0]
            hidden = np.maximum(first, 0)
            out = (hidden @ self.net[1]).reshape(-1, CONTEXTS, OPS) + self.base.astype(np.float32)
            p = np.exp(out - out.max(2, keepdims=True))
            p /= p.sum(2, keepdims=True)
            wrong = ((p * c.sum(2, keepdims=True) - c) / 128).reshape(128, -1)
            back = [x.T @ ((wrong @ self.net[1].T) * (first > 0)), hidden.T @ wrong]
            self.ticks += 1
            for w, g, m, v in zip(self.net, back, self.speed, self.square, strict=True):
                m += 0.1 * (g - m)
                v += 0.001 * (g * g - v)
                w -= 0.002 * (m / (1 - 0.9**self.ticks)) / (np.sqrt(v / (1 - 0.999**self.ticks)) + 1e-8)

    def learn(self, clock):
        self.settle()
        if self.without:
            return
        programs, values = draw_many(self.weights, 6000, self.seeded(10**6 + self.ticks), 30)
        real = self.rng.sample(sorted(self.right), min(3000, len(self.right)))
        rows = [lang3.values(p, 12, 20_000) for p in real]
        real = [(p, v) for p, v in zip(real, rows, strict=True) if None not in v]
        if real:
            programs = programs + [p for p, _ in real] * 2
            values = np.concatenate([values, np.array([v for _, v in real] * 2, np.int64)])
        self.train(programs, values, clock.seconds * 0.03, clock)

    def round(self, world, tasks, number, clock):
        if self.without or not self.ticks and "net" not in self.stored:
            return tasks.draw(self.weights, STEPS, self.seeded(number))
        if self.exam:
            return tasks.draw_each(self.tables(self.sight), 4 * STEPS, self.seeded(number))
        some = self.numbers.choice(len(self.rows), min(1500, len(self.rows)), replace=False)
        from tournament.workshop import Tasks

        part = Tasks(self.rows[some])
        return [
            (int(some[k]), p, s, h)
            for k, p, s, h in part.draw_each(self.tables(self.sight[some]), STEPS, self.seeded(number))
        ]

    def keep(self):
        flat = np.concatenate([w.ravel() for w in self.net]).astype(np.float16)
        return {"net": base64.b64encode(flat.tobytes()).decode()} if not self.without else {}
