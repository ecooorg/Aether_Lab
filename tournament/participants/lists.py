"""S4 A richer language: the same simple search, in a language that also has lists.

QSynt (Gauthier and Urban) reports that lists opened sequences its language could not reach before. New programs are
drawn from the habits of right ones, and right ones are changed. Accumulates: right programs and their habits.
Early sign of failure: no right program uses a list. Without: the same search without the two operations for lists.
"""

from __future__ import annotations

import ctypes

import numpy as np

from tournament import lang3
from tournament import lists as language
from tournament.workshop import FUEL, HIT, HITS, ptr

from .common import STEPS, Worker

OPS = len(language.LETTERS)


class Participant(Worker):
    def begin(self, world, clock):
        self.room = np.zeros(HITS, HIT)
        self.settle()

    def settle(self):
        start = np.empty((language.PLACES, OPS))
        start[:, :5] = 0.5 / 5 * np.array([0.6, 1, 0.8, 1.8, 0.8])
        start[:, 5:] = 0.5 / 11 * np.array([1.4, 1.4, 1.4, 1, 1, 0.9, 1.1, 0.5, 0.4, 0.6, 0.6])
        start[0, :5] *= 0.05
        counts = np.zeros_like(start)
        for text in self.right:
            stack: list[int] = []
            for letter in text:
                n = language.ARITY[letter]
                for k, child in enumerate(stack[len(stack) - n :] if n else []):
                    counts[1 + language.CODE[letter] * 5 + k, child] += 1
                del stack[len(stack) - n :]
                stack.append(language.CODE[letter])
            counts[0, stack[0]] += 1
        counts[-1] = counts[1:-1].sum(0) * 0.02
        self.habits = np.cumsum((counts + 40 * start) / (counts.sum(1, keepdims=True) + 40), 1)
        texts = [p for p in self.right if len(p) <= 60]
        self.parents = len(texts)
        self.text = np.array([language.CODE[c] for p in texts for c in p] + [0], np.int32)
        self.at = np.cumsum([0, *map(len, texts)]).astype(np.int32)

    def round(self, world, tasks, number, clock):
        made = ctypes.c_int64()
        count = language.lib().lists_run(
            tasks.at, ptr(self.text), ptr(self.at), self.parents, ptr(self.habits), OPS - 2 if self.without else OPS,
            STEPS, FUEL, self.seeded(number), ptr(self.room), HITS, ctypes.addressof(made),
        )  # fmt: skip
        name = language.LETTERS
        return [
            (int(h["task"]), "".join(name[c] for c in h["code"][: h["len"]]), int(h["source"]), 0)
            for h in self.room[:count]
        ]

    def recall(self, rows):
        have = {}
        for text in sorted(self.right, key=len):
            have.setdefault(tuple(lang3.values(text, 12, 20_000)), text)
        found = ((k, have.get(tuple(row))) for k, row in enumerate(rows.tolist()))
        return [(k, text, -1, 0) for k, text in found if text]

    def learn(self, clock):
        self.settle()
