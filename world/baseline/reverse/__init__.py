"""Reverse made of stand-ins only: goals at random, one fixed forecast, no doubt, no drives."""

from __future__ import annotations

import random
from pathlib import Path

from world.baseline import plain
from world.session.halves import Notes

SHARES = {"explorer": 0.0, "solver": 1.0, "critic": 0.0, "dreamer": 0.0}
CHANCE = 0.05


class Half:
    def __init__(self, memory: Path | None, seed: int, without: frozenset[str] = frozenset()) -> None:
        self._rng = random.Random(f"reverse:{seed}")

    def shares(self):
        return dict(SHARES)

    def explore(self, views, count, tools):
        return plain.random_goals(views, count, CHANCE, self._rng)

    def forecast(self, views, tools):
        return [CHANCE] * len(views)

    def criticise(self, answers, views, tools):
        return []

    def learn(self, results):
        pass

    def feel(self, energy):
        return Notes()

    def save(self, folder: Path) -> None:
        pass
