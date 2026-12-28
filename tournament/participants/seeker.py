"""P5 Goals of its own: `chooser` that sets itself a goal, holds to it, and ends it as reached or given up.

A goal is a group of sequences and a number of them to solve. Half of every round of practice goes to the goal, the
other half to any unsolved sequence. The agent takes the group where work lately paid most, with a fifth of its goals
drawn from any, asks for two in a hundred of what is still unsolved there, and gives the goal up after a fixed number
of rounds. A group it gave up is left alone for the next goals. Goals, the record and what was solved stay in memory,
so a later life goes on where this one stopped. Accumulates: what `chooser` accumulates, its solved sequences and its
goals. Early sign of failure: goals end only by giving up. Chance: the same goals on groups drawn at random.
"""

from __future__ import annotations

import math

import numpy as np

from . import chooser

PATIENCE, SHARE, FEWEST, BARRED, OPEN = 60, 0.02, 3, 5, 40


class Participant(chooser.Participant):
    OPEN = OPEN  # unsolved sequences a group needs to be worth a goal

    def begin(self, world, clock):
        super().begin(world, clock)
        self.names = [t.id for t in world.tasks]
        known = set(self.stored.get("solved", []))
        self.solved = np.fromiter((name in known for name in self.names), bool, len(self.names))
        self.known_solved = known
        self.goal = self.stored.get("goal")
        self.barred: list[int] = self.stored.get("barred", [])
        self.goals = dict(self.stored.get("goals", {"set": 0, "reached": 0, "dropped": 0}))

    def set_goal(self, open_: np.ndarray) -> None:
        left = np.bincount(self.group[open_], minlength=len(self.record))
        fit = np.flatnonzero(left >= self.OPEN)
        allowed = np.array([g for g in fit if g not in self.barred], int)
        if not len(allowed):
            allowed = fit
        if not len(allowed):
            self.goal = None
            return
        if self.choice != "chance" and self.numbers.random() >= 0.2:
            group = self.pick_group(allowed, open_)
        else:
            group = int(self.numbers.choice(allowed))
        want = max(FEWEST, math.ceil(SHARE * left[group]))
        self.goal = {"group": group, "want": want, "got": 0, "rounds": 0}
        self.goals["set"] += 1

    def pick_group(self, allowed: np.ndarray, open_: np.ndarray) -> int:
        """The group an own goal goes to: where work lately paid most."""
        return int(allowed[np.argmax(self.expected()[allowed])])

    def goal_rows(self, mine: np.ndarray, count: int) -> np.ndarray:
        return self.numbers.choice(mine, count, replace=False)

    def open_rows(self) -> np.ndarray:
        """The sequences practice may go to."""
        return np.flatnonzero(~self.solved)

    def practice_rows(self):
        open_ = self.open_rows()
        count = min(chooser.ROWS, len(open_))
        if not count:
            self.last = open_
            return np.arange(min(chooser.ROWS, len(self.rows)))
        if self.goal is None:
            self.set_goal(open_)
        mine = open_[self.group[open_] == self.goal["group"]] if self.goal else open_[:0]
        near = self.goal_rows(mine, min(count // 2, len(mine))) if len(mine) else mine
        rest = np.setdiff1d(open_, near, assume_unique=True)
        far = self.numbers.choice(rest, min(count - len(near), len(rest)), replace=False)
        self.last = np.concatenate([near, far]).astype(int)
        return self.last

    def harvest(self, world, tasks, hits, done, credit=None):
        practising = not self.exam and len(self.last) > 0
        before = self.solved.copy() if practising else None
        count = super().harvest(world, tasks, hits, done, credit)
        if practising and self.goal:
            new = np.flatnonzero(self.solved & ~before)
            self.goal["got"] += int((self.group[new] == self.goal["group"]).sum())
            self.goal["rounds"] += 1
            if self.goal["got"] >= self.goal["want"]:
                self.goals["reached"] += 1
                self.goal = None
            elif self.goal["rounds"] >= PATIENCE:
                self.goals["dropped"] += 1
                self.barred = [*self.barred, self.goal["group"]][-BARRED:]
                self.goal = None
        return count

    def note(self) -> dict:
        return {**self.goals, "solved": len(self.known_solved)}

    def keep(self):
        now = {name for name, hit in zip(self.names, self.solved, strict=True) if hit}
        self.known_solved |= now
        return {
            **super().keep(),
            "solved": sorted(self.known_solved),
            "goal": self.goal,
            "barred": self.barred,
            "goals": self.goals,
        }
