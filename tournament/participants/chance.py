"""Control: draws random programs with the shared engine and keeps nothing but its trust in answers."""

from __future__ import annotations

from .common import STEPS, Worker


class Participant(Worker):
    def round(self, world, tasks, number, clock):
        return tasks.draw(self.weights, STEPS, self.seeded(number))
