"""Genesis made of stand-ins only: B0, or B1 with questions at random places. Learns nothing."""

from __future__ import annotations

import random
from pathlib import Path

from world.baseline import plain
from world.session.halves import Notes


class Half:
    pieces: dict = {}
    asks = False

    def __init__(self, memory: Path | None, seed: int, without: frozenset[str] = frozenset()) -> None:
        self._rng = random.Random(f"genesis:{seed}")

    def solve(self, goals, others, ask, tools):
        return plain.solve(goals, others, ask, tools, self._rng if self.asks else None)

    def reconsider(self, doubts, ask, tools):
        return []

    def learn(self, results):
        pass

    def dream(self, tools):
        return Notes()

    def save(self, folder: Path) -> None:
        pass
