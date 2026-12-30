"""The far island with a pit and a shelf: what is buried in the pit comes up on the shelf two days later.

Beside the pit the act `ripen` is offered as "away": done on a thing laid there, which comes back somewhere else and
later. Nothing says where or when. Things come up in the order in which they were buried, one at a time, and wait on the
shelf until taken. Only one who remembers what it buried two days before can tell what made what.
"""

from .far_world import FarIsland
from .late_laws import RIPE, LateLaws
from .world import DAY, DIRS, SLOTS

PIT, SHELF = (10, 12), (5, 5)
LAG = 2 * DAY  # steps between burying and coming up


class LateIsland(FarIsland):
    PLACES = (PIT, SHELF)

    def __init__(self, seed: int, change: str | None = None, change_day: int = 4):
        super().__init__(seed, change, change_day)
        self.laws = LateLaws(seed)
        self.buried: list = []  # (thing, step from which it comes up), oldest first

    def senses(self) -> dict:
        senses = super().senses()
        if self.near(PIT):
            senses["offers"] += (("ripen", "away"),)
        return senses

    def _look(self, cell):
        if cell == PIT:
            return ("pit",)
        if cell == SHELF and cell not in self.things:
            return ("shelf",)
        return super()._look(cell)

    def _handle(self, kind, action):
        if kind == "put" and 0 <= action[1] < SLOTS and self.bag[action[1]] is not None:
            dx, dy = DIRS[action[2]]
            if (self.x + dx, self.y + dy) == PIT:
                self.buried.append((self.bag[action[1]], self.step_count + LAG))
                self.bag[action[1]] = None
                self.found.setdefault("bury", self.step_count)
                return
        elif kind == "take":
            dx, dy = DIRS[action[1]]
            thing = self.things.get(SHELF)
            if (self.x + dx, self.y + dy) == SHELF and thing and thing.surface in RIPE and None in self.bag:
                self.found.setdefault("ripen", self.step_count)
        super()._handle(kind, action)

    def _pass_time(self):
        waiting = self.things.get(SHELF)
        super()._pass_time()
        if waiting and SHELF in self.fixed:
            self.things[SHELF] = waiting  # the sea of a new season does not reach the shelf
        if SHELF not in self.things and self.buried and self.buried[0][1] <= self.step_count:
            thing = self.buried.pop(0)[0]
            self.things[SHELF] = self.laws.apply("ripen", thing)[0]


__all__ = ["LAG", "PIT", "SHELF", "LateIsland"]
