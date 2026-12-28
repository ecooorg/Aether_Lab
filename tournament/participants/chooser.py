"""P3 Own choice: `library` that decides itself which unsolved sequences its practice goes to, and says beforehand
which it expects to solve.

Sequences are put into groups by their look. The agent keeps, for every group, how often work on it lately brought a
solution, gives most of the next round to the groups where that was most often, and a fifth to any, so that a group it
gave up can show itself again. The same numbers are its forecast for a sequence not yet tried: what it believes it can
do. Accumulates: what `library` accumulates, and its record by group. Early sign of failure: the choice settles on a few
groups that run dry. Chance: the same work on unsolved sequences drawn at random, the record kept but not used.
"""

from __future__ import annotations

import numpy as np

from . import library
from .network import look

GROUPS, ROWS, FADE = 64, 3000, 0.9


class Participant(library.Participant):
    def begin(self, world, clock):
        super().begin(world, clock)
        sight = look(self.rows).astype(np.float32)
        centres = np.array(self.stored.get("centres", []), np.float32)
        if not len(centres):
            self.middle = np.stack([sight.mean(0), sight.std(0) + 0.05])
            picked = np.random.default_rng(7).choice(len(sight), min(GROUPS, len(sight)), replace=False)
            centres = self.scaled(sight[picked])
        else:
            self.middle = np.array(self.stored["middle"], np.float32)
        self.centres = centres
        seen = self.scaled(sight)
        parts = range(0, max(1, len(seen)), 5000)
        self.group = np.concatenate([(seen[a : a + 5000] @ centres.T).argmax(1) for a in parts])
        record = self.stored.get("record")
        self.record = np.array(record, float) if record else np.zeros((len(centres), 2))  # solved, sequences worked on
        self.solved = np.zeros(len(self.rows), bool)
        self.done_now: set[str] = set()
        self.last = np.empty(0, int)

    def scaled(self, sight):
        made = (sight - self.middle[0]) / self.middle[1]
        return made / (np.linalg.norm(made, axis=1, keepdims=True) + 1e-6)

    def expected(self) -> np.ndarray:
        """By group: the share of worked-on sequences that were then solved, cautious while there are few."""
        return (self.record[:, 0] + 1) / (self.record[:, 1] + 100)

    def forecast(self) -> np.ndarray:
        return self.expected()[self.group]

    def practice_rows(self):
        unsolved = np.flatnonzero(~self.solved)
        if not len(unsolved):
            self.last = unsolved
            return np.arange(min(ROWS, len(self.rows)))
        count = min(ROWS, len(unsolved))
        if self.choice != "chance":
            want = self.expected()[self.group[unsolved]]
            # most to the best groups, a fifth to any
            weight = want**4 / (want**4).sum() * 0.8 + 0.2 / len(unsolved)
            self.last = self.numbers.choice(unsolved, count, replace=False, p=weight / weight.sum())
        else:
            self.last = self.numbers.choice(unsolved, count, replace=False)
        return self.last

    def harvest(self, world, tasks, hits, done, credit=None):
        before = len(done)
        count = super().harvest(world, tasks, hits, done, credit)
        if not self.exam and len(self.last):
            if len(done) > before:
                self.solved |= np.fromiter((t.id in done for t in tasks), bool, len(tasks))
            fresh = self.solved[self.last]
            self.record *= FADE ** (1 / 20)
            np.add.at(self.record[:, 1], self.group[self.last], 1)
            np.add.at(self.record[:, 0], self.group[self.last[fresh]], 1)
            self.last = np.empty(0, int)
        return count

    def keep(self):
        return {
            **super().keep(),
            "centres": np.round(self.centres, 4).tolist(),
            "middle": np.round(self.middle, 5).tolist(),
            "record": np.round(self.record, 3).tolist(),
        }
