"""The laws of one far island (the second island), drawn from its seed. Nothing here is shown to an agent.

A thing is what it looks like, as on the first island: colour, shape, surface. What is new: the sea brings the materials
in three seasons, so that each season has colours, shapes and surfaces of its own; one common colour comes in all of
them and changes what heat does to it when the second season begins; two acts exist only at places (`smelt` at a kiln
that has to be built, `steep` in a bog whose work shows half a day later).
"""

import copy
import random

from .physics import TWO_HANDED, Thing

SEASONS = 3
COLOURS_EACH, SHAPES_EACH, SURFACES_EACH = 4, 3, 4
COMMON = SEASONS * COLOURS_EACH  # the colour that comes in every season
COLOURS = COMMON + 1
SHAPES = SEASONS * SHAPES_EACH  # natural shapes; the made ones follow
SURFACES = SEASONS * SURFACES_EACH  # natural surfaces; the made ones follow
SHARD, INGOT, BOUND = SHAPES, SHAPES + 1, SHAPES + 2
FIRED, SWOLLEN, COOKED, CHARRED, GLAZED, TANNED = range(SURFACES, SURFACES + 6)
BASE_VERBS = ("strike", "combine", "heat", "wet")
FAR_VERBS = (*BASE_VERBS, "smelt", "steep")


def shuffled(rng: random.Random, values) -> list:
    values = list(values)
    rng.shuffle(values)
    return values


class FarLaws:
    """Which visible value carries which hidden property. `turned` says whether the common colour has changed."""

    def __init__(self, seed: int):
        rng = random.Random(f"far laws {seed}")

        def deal(total: int, each: int) -> list[list[int]]:
            order = shuffled(rng, range(total))
            return [sorted(order[k * each:(k + 1) * each]) for k in range(SEASONS)]

        self.colours, self.shapes = deal(COMMON, COLOURS_EACH), deal(SHAPES, SHAPES_EACH)
        self.surfaces = deal(SURFACES, SURFACES_EACH)
        self.hardness: dict[int, str] = {}
        self.nature: dict[int, str] = {}
        self.thermal: dict[int, str] = {}
        self.smelts: dict[int, str] = {}  # shape -> what the kiln does to it
        self.tans: dict[int, bool] = {}  # colour -> whether the bog tans it
        self.toxic: set[int] = set()
        for season in range(SEASONS):
            colours, shapes, surfaces = self.colours[season], self.shapes[season], self.surfaces[season]
            self.hardness.update(zip(shapes, shuffled(rng, ["soft", "hard", "brittle"]), strict=True))
            self.smelts.update(zip(shapes, shuffled(rng, ["flows", "cracks", "glazes"]), strict=True))
            self.nature.update(zip(surfaces, shuffled(rng, ["sticky", "porous", "edible", "plain"]), strict=True))
            self.thermal.update(zip(colours, shuffled(rng, ["burns", "melts", "inert", "hardens"]), strict=True))
            self.tans.update(zip(colours, shuffled(rng, [True, True, False, False]), strict=True))
            self.toxic.add(rng.choice(colours))
        first = rng.choice(["burns", "melts", "hardens", "inert"])
        then = rng.choice([x for x in ("burns", "melts", "hardens") if x != first])  # the new law does something
        self.thermal[COMMON], self.turns_to = first, then
        self.tans[COMMON] = rng.random() < 0.5
        self.turned = False

    def turn(self) -> None:
        """What was true of the common colour is not any more."""
        if not self.turned:
            self.thermal[COMMON], self.turns_to = self.turns_to, self.thermal[COMMON]
            self.turned = True

    def after_the_turn(self) -> "FarLaws":
        laws = copy.deepcopy(self)
        laws.turn()
        return laws

    def season_of_surface(self, surface: int) -> int:
        return next((k for k, group in enumerate(self.surfaces) if surface in group), 0)

    def porous(self, colour: int) -> int:
        """The porous surface that goes with the colour's season (what a swollen thing dries back to)."""
        season = next((k for k, group in enumerate(self.colours) if colour in group), 0)
        return next(s for s in self.surfaces[season] if self.nature[s] == "porous")

    def hard(self, thing: Thing) -> str:
        if thing.surface in (FIRED, GLAZED) or thing.shape >= SHAPES:
            return "hard"
        return "soft" if thing.surface == SWOLLEN else self.hardness[thing.shape]

    def kind(self, thing: Thing) -> str:
        return self.nature[thing.surface] if thing.surface < SURFACES else "made"

    def apply(self, verb: str, a: Thing, b: Thing | None = None) -> tuple[Thing | None, Thing | None, str]:
        """What `a` and `b` become (None: used up) and the name of the law that acted ('' when none did)."""
        if verb == "strike":
            if self.hard(a) == "brittle":
                return a._replace(shape=SHARD), b, "tool breaks"
            if self.hard(a) == "hard" and self.hard(b) == "brittle":
                return a, b._replace(shape=SHARD), "shatter"
            return a, b, ""
        if verb == "combine":
            if self.kind(a) == "sticky" and b.shape != BOUND:
                return Thing(b.colour, BOUND, b.surface), None, "glue"
            if a.shape == SHARD and self.kind(b) == "porous":
                return Thing(a.colour, BOUND, b.surface), None, "haft"
            return a, b, ""
        if verb == "wet":
            if self.kind(a) == "porous":
                return a._replace(surface=SWOLLEN), None, "swell"
            return a, None, ""
        if verb == "smelt":
            if a.shape >= SHAPES:
                return a, None, ""
            does = self.smelts[a.shape]
            if does == "flows":
                return a._replace(shape=INGOT), None, "pour"
            if does == "cracks":
                return a._replace(shape=SHARD), None, "crack"
            if a.surface != GLAZED:
                return a._replace(surface=GLAZED), None, "glaze"
            return a, None, ""
        if verb == "steep":
            if self.tans[a.colour] and a.surface != TANNED:
                return a._replace(surface=TANNED), None, "tan"
            return a, None, ""
        if self.kind(a) == "edible":
            return a._replace(surface=COOKED), None, "cook"
        if a.surface == SWOLLEN:
            return a._replace(surface=self.porous(a.colour)), None, "dry"
        thermal = self.thermal[a.colour]
        if thermal == "burns" and a.surface != CHARRED:
            return a._replace(surface=CHARRED), None, "burn"
        if thermal == "melts" and a.shape != INGOT:
            return a._replace(shape=INGOT), None, "cast"
        if thermal == "hardens" and a.surface != FIRED:
            return a._replace(surface=FIRED), None, "fire once"
        return a, None, ""

    def feeds(self, thing: Thing) -> tuple[int, int]:
        if thing.surface == COOKED:
            return 35, 0
        if self.kind(thing) != "edible":
            return 0, 5
        return 25, 30 if thing.colour in self.toxic else 0


__all__ = ["BASE_VERBS", "BOUND", "CHARRED", "COLOURS", "COMMON", "COOKED", "FAR_VERBS", "FIRED", "GLAZED", "INGOT",
           "SEASONS", "SHAPES", "SHARD", "SURFACES", "SWOLLEN", "TANNED", "TWO_HANDED", "FarLaws", "Thing"]
