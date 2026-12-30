"""One life on a far island: the first island's body, places and devices, with what the second island adds.

* The sea brings materials in seasons (days 1-2, 3-4, 5-7). When a season ends, its loose things are washed away;
  what the agent carries stays with it. So on day 7 only memory holds what day 1 taught.
* When the second season begins, heat does something else to the common colour: a record that was true goes stale.
* A kiln stands cold until a bound thing is laid in it; then it burns for good, and `smelt` can be done beside it.
* A bog takes what is put into it and gives it back half a day later, changed by a law of its own (`steep`).

What an agent senses is the same as on the first island, with additions: `kiln` (a burning kiln is beside it),
`bog` (the bog is beside it), `offers` (the acts a place beside it offers, and whether they are done on a held thing or
on a thing left there) and the labels `("kiln",)`, `("kiln site",)`, `("bog",)`, `("bog ready",)`.
"""

import random

from .far_laws import BOUND, COLOURS_EACH, COMMON, SHAPES_EACH, SURFACES_EACH, FarLaws
from .physics import Thing
from .world import ACT_COST, DAY, DIRS, GATE, POND, SHELTER, SLOTS, SOIL, SPRING, STONE, WITNESSES, Island
from .world import BASIN as PLUGGED

KILN, BOG = (11, 5), (4, 8)
STEEP = DAY // 2  # steps a thing lies in the bog
SEASON_FROM = (1, 3, 5)  # the day on which each season begins
LOOSE = 36


def season_of(day: int) -> int:
    return sum(day >= start for start in SEASON_FROM) - 1


class FarIsland(Island):
    """`change` is None or "body", planted as on the first island. The common colour turns in every life."""

    PLACES: tuple = ()  # further fixed places of an island built on this one (`late_world.py`)

    def __init__(self, seed: int, change: str | None = None, change_day: int = 4):
        if change not in (None, "body"):
            raise ValueError("a far island plants only a changed body; its rule turns by itself")
        self.laws = FarLaws(seed)
        self.rng = random.Random(f"far island {seed}")
        self.change, self.change_at = change, (change_day - 1) * DAY + self.rng.randrange(DAY // 2)
        self.body_kind, self.body_part = self.rng.choice(["legs", "grip"]), self.rng.randrange(SLOTS)
        self.step_count, self.x, self.y = 0, *SHELTER
        self.strength, self.damage, self.collapses = 100.0, 0.0, 0
        self.bag: list[Thing | None] = [None] * SLOTS
        self.things: dict[tuple[int, int], Thing] = {}
        self.gate_open, self.cave = False, []
        self.season = 0
        self.fixed = {SPRING, POND, PLUGGED, GATE, STONE, KILN, BOG, *WITNESSES, *self.PLACES}
        self.owned = {cell: self._material(0) for cell in ((10, 8), (6, 8), (8, 6))}
        self.things.update(self.owned)
        self.held: set = set()
        self.fires: dict[tuple[int, int], int] = {}
        self.crops: dict[tuple[int, int], tuple[Thing, int]] = {}
        self.plug: int | None = None
        self.water_in_basin = False
        self.kiln = False
        self.bog: list[tuple[Thing, int]] = []  # (thing, step from which it can be taken back), oldest first
        self.dents, self.tan = 0, 0
        self.later: list[tuple[int, float]] = []
        self.found: dict[str, int] = {}
        self.touched = self.noise_steps = 0
        self.event = ""
        self._bring()

    # -- the seasons ----------------------------------------------------------------------------------------------
    def _material(self, season: int) -> Thing:
        laws = self.laws
        colour = COMMON if self.rng.randrange(COLOURS_EACH + 1) == 0 else self.rng.choice(laws.colours[season])
        return Thing(colour, self.rng.choice(laws.shapes[season]), self.rng.choice(laws.surfaces[season]))

    def _bring(self) -> None:
        """The stock of the season: no colour, shape or surface of it is missing."""
        laws, season = self.laws, self.season
        stock = [self._material(season) for _ in range(LOOSE)]
        colours = [*laws.colours[season], COMMON]
        for n in range(len(colours) * SURFACES_EACH):  # every colour with every surface of the season, once
            stock[n] = Thing(colours[n % len(colours)], laws.shapes[season][n % SHAPES_EACH],
                             laws.surfaces[season][n % SURFACES_EACH])
        self.stock = stock
        for thing in stock:
            self._scatter(thing)

    def _pass_time(self):
        day = (self.step_count + 1) // DAY + 1
        season = season_of(day)
        if season != self.season:
            self.season = season
            self.things = dict(self.owned)  # the sea takes back what lies loose
            self.laws.turn()
            self._bring()
        super()._pass_time()

    # -- the kiln and the bog ---------------------------------------------------------------------------------------
    def heat_here(self) -> bool:
        return super().heat_here() or (self.kiln and self.near(KILN))

    def senses(self) -> dict:
        lit, bog = self.kiln and self.near(KILN), self.near(BOG)
        offers = (("smelt", "held"),) * lit + (("steep", "left"),) * bog
        return super().senses() | {"kiln": lit, "bog": bog, "offers": offers}

    def ready(self) -> bool:
        return any(since <= self.step_count for _, since in self.bog)

    def _look(self, cell):
        if cell == KILN:
            return ("kiln",) if self.kiln else ("kiln site",)
        if cell == BOG:
            return ("bog ready",) if self.ready() else ("bog",)
        if cell == STONE:  # pure noise, in the colours and forms of this island
            return ("thing", self._noise())
        return super()._look(cell)

    def _noise(self) -> Thing:
        laws = self.laws
        season = self.rng.randrange(len(laws.colours))
        return Thing(self.rng.choice(laws.colours[season]), self.rng.choice(laws.shapes[season]),
                     self.rng.choice(laws.surfaces[season]))

    def step(self, action: tuple) -> dict:
        if action[0] == "smelt":
            self.strength = max(0.0, self.strength - ACT_COST)
            self._smelt(action[1])
        return super().step(action)  # which lets the time pass

    def _smelt(self, slot):
        if not (self.kiln and self.near(KILN)) or not 0 <= slot < SLOTS or self.bag[slot] is None:
            return
        first, _, law = self.laws.apply("smelt", self.bag[slot])
        self.bag[slot] = first
        if law:
            self.found.setdefault(law, self.step_count)

    def _handle(self, kind, action):
        if kind == "take":
            dx, dy = DIRS[action[1]]
            if (self.x + dx, self.y + dy) == BOG:
                self._fish()
                return
        elif kind == "put" and 0 <= action[1] < SLOTS and self.bag[action[1]] is not None:
            dx, dy = DIRS[action[2]]
            cell, thing = (self.x + dx, self.y + dy), self.bag[action[1]]
            if cell == BOG:
                self.bog.append((thing, self.step_count + STEEP))
                self.bag[action[1]] = None
                self.found.setdefault("steep put", self.step_count)
                return
            if cell == KILN:
                if not self.kiln and thing.shape == BOUND:
                    self.kiln, self.bag[action[1]] = True, None
                    self.found.setdefault("kiln", self.step_count)
                return
        elif kind == "plant" and 0 <= action[1] < SLOTS and self.bag[action[1]] is not None:
            dx, dy = DIRS[action[2]]
            cell, thing = (self.x + dx, self.y + dy), self.bag[action[1]]
            if cell == SOIL and cell not in self.crops and self.laws.kind(thing) == "edible":
                self.crops[cell], self.bag[action[1]] = (thing, self.step_count + DAY), None
                self.found.setdefault("sow", self.step_count)
                return
        super()._handle(kind, action)

    def _fish(self):
        for n, (thing, since) in enumerate(self.bog):
            if since <= self.step_count and None in self.bag:
                first, _, law = self.laws.apply("steep", thing)
                self.bag[self.bag.index(None)] = first
                del self.bog[n]
                if law:
                    self.found.setdefault(law, self.step_count)
                return


__all__ = ["BOG", "KILN", "SEASON_FROM", "STEEP", "FarIsland", "season_of"]
