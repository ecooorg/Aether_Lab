"""S5 Several networks that learned differently, instead of one.

In QSynt one network stopped finding new solutions; a second one, trained on other data, started the growth again. Three
networks of the kind of `network` learn here from different parts of the programs and see different sides of a sequence;
they take turns in proposing. Accumulates: three small networks. Early sign of failure: they propose the same programs.
Without: one network that sees everything and has the training time of all three.
"""

from __future__ import annotations

import base64

import numpy as np

from . import network


class Participant(network.Participant):
    STATE = ("net", "speed", "square", "ticks")

    def begin(self, world, clock):
        self.without = False  # there is a network in either arm
        self.count = 1 if self.off else 3
        kept = self.stored.get("nets", [])
        self.states = []
        for k in range(self.count):
            self.stored = {**self.stored, "net": kept[k]} if kept else self.stored
            super().begin(world, clock)
            if not kept:
                self.net[0] = np.random.default_rng(5 + k).normal(0, 0.12, self.net[0].shape).astype(np.float32)
            self.states.append({name: getattr(self, name) for name in self.STATE})
        self.full_sight = self.sight

    def take(self, k):
        """Makes the k-th network the one at work, with its own side of a sequence."""
        self.at_work = k
        for name in self.STATE:
            setattr(self, name, self.states[k][name])
        self.sight = self.seen(self.full_sight)

    def seen(self, sight):
        if self.count == 1:
            return sight
        made = sight.copy()
        made[:, np.arange(made.shape[1]) % (self.count + 1) == self.at_work] = 0
        return made

    def train(self, programs, values, seconds, clock):
        for k in range(self.count):
            self.take(k)
            part = slice(None)
            if self.count > 1:
                part = np.flatnonzero(np.arange(len(programs)) % self.count != k)  # two thirds of the programs
            some = programs if self.count == 1 else [programs[i] for i in part]
            super().train(some, values[part], seconds / self.count, clock)
            self.states[k]["ticks"] = self.ticks

    def round(self, world, tasks, number, clock):
        self.take(number % self.count)
        return super().round(world, tasks, number, clock)

    def keep(self):
        made = []
        for state in self.states:
            flat = np.concatenate([w.ravel() for w in state["net"]]).astype(np.float16)
            made.append(base64.b64encode(flat.tobytes()).decode())
        return {"nets": made}
