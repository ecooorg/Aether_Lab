"""S6 Learns to rewrite: which change turns a right program into one for the sequence at hand.

QSynt was trained to turn a program into a similar one and found many solutions that way. `analogy` keeps the changes
seen between right programs too, but uses the same ones for every sequence. Here a small model learns from all pairs of
right programs which change leads to a sequence that looks like this one. Similar sequences are treated together,
starting from right programs that resemble them. Accumulates: changes, the model, right programs. Early sign of failure:
the model's changes hit no more often than the most frequent ones. Without: the same changes by frequency, no model.
"""

from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np

from tournament.workshop import FAILED, Table, Weights, spans

from .common import STEPS, Worker, rows_of
from .network import look


class Participant(Worker):
    EDITS, GROUP, NEAR = 1500, 25, 300

    def begin(self, world, clock):
        self.rows, self.numbers = rows_of(world.tasks), np.random.default_rng(self.seed)
        self.draws, self.model, self.edits, self.parents = Weights(leaf=0.5), None, [], []
        self.lessons = np.empty((0, 2), np.int64)
        self.settle()
        if self.right:
            self.train(clock, clock.seconds * 0.06)

    def settle(self):
        texts = [p for p in sorted(self.right, key=len) if len(p) <= 40][:15_000]
        if len(texts) < 100:
            return
        table = Table(texts, 20_000)
        rows = table.values.copy()
        good = np.flatnonzero((rows != FAILED).all(1))
        self.parents = [texts[k] for k in good]
        sight = look(rows[good])
        self.middle, self.spread = sight.mean(0), sight.std(0) + 0.05
        self.sight = self.scaled(sight)
        self.far = self.scaled(look(self.rows))
        places: dict[tuple[str, str], list[tuple[str, int]]] = defaultdict(list)
        for k, text in enumerate(self.parents):
            for end, start in enumerate(spans(text)):
                if end + 1 - start <= 12:
                    places[text[:start], text[end + 1 :]].append((text[start : end + 1], k))
        seen: Counter[tuple[str, str]] = Counter()
        pairs = []
        for parts in places.values():
            for a, _ in parts[:40]:
                for b, k in parts[:40]:
                    if a != b:
                        seen[a, b] += 1
                        pairs.append(((a, b), k))
        self.edits = [edit for edit, _ in seen.most_common(self.EDITS)]
        number = {edit: k for k, edit in enumerate(self.edits)}
        self.often = np.array([seen[e] for e in self.edits], float) if self.edits else np.ones(1)
        self.often = np.sqrt(self.often) / np.sqrt(self.often).sum()
        some = [(number[e], k) for e, k in pairs if e in number]
        self.lessons = np.array(some, np.int64).reshape(-1, 2)
        self.model = None

    def scaled(self, sight):
        made = (sight - self.middle) / self.spread
        return (made / (np.linalg.norm(made, axis=1, keepdims=True) + 1e-6)).astype(np.float32)

    def train(self, clock, seconds):
        """From the look of the sequence that came out to the change that led there."""
        if self.off or len(self.lessons) < 500:
            return
        w = np.zeros((self.sight.shape[1], len(self.edits)), np.float32)
        base, square = np.log(self.often + 1e-9).astype(np.float32), np.zeros_like(w)
        end = clock.used + seconds
        while clock.used < end:
            pick = self.lessons[self.numbers.integers(0, len(self.lessons), 512)]
            x = self.sight[pick[:, 1]]
            out = x @ w + base
            p = np.exp(out - out.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            p[np.arange(len(pick)), pick[:, 0]] -= 1
            slope = x.T @ p / len(pick) + 1e-4 * w
            square += 0.02 * (slope * slope - square)
            w -= 0.02 * slope / (np.sqrt(square) + 1e-5)
        self.model = (w, base)

    def round(self, world, tasks, number, clock):
        if not self.edits or (not self.exam and number % 4 == 0):
            return tasks.draw(self.draws, STEPS, self.seeded(number))
        lead = int(self.numbers.integers(0, len(self.rows)))
        group = np.argsort(-(self.far @ self.far[lead]))[: self.GROUP]
        centre = self.far[group].mean(0)
        near = np.argsort(-(self.sight @ centre))[: self.NEAR]
        worth = self.often
        if self.model:
            out = self.far[group] @ self.model[0] + self.model[1]
            p = np.exp(out - out.max(1, keepdims=True))
            worth = (p / p.sum(1, keepdims=True)).mean(0) + 1e-6
        return tasks.edit(
            [self.parents[k] for k in near], self.edits, worth, self.draws, STEPS // 4, self.seeded(number)
        )

    def learn(self, clock):
        self.settle()
        if self.edits:
            self.train(clock, clock.seconds * 0.02)
