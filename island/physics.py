"""The laws of one world, drawn from its seed. A thing is what it looks like: colour, shape, surface.

Nothing here is shown to an agent. It learns the laws only from what its own acts change.
"""

import random
from typing import NamedTuple

COLOURS = 6
SHAPES = 4  # natural shapes; the made ones follow
SURFACES = 5  # natural surfaces; the made ones follow
SHARD, INGOT, BOUND = SHAPES, SHAPES + 1, SHAPES + 2
FIRED, SWOLLEN, COOKED, CHARRED = SURFACES, SURFACES + 1, SURFACES + 2, SURFACES + 3
FEATURES = ("colour", "shape", "surface")
VERBS = ("strike", "combine", "heat", "wet")
TWO_HANDED = ("strike", "combine")


class Thing(NamedTuple):
    colour: int
    shape: int
    surface: int


class Laws:
    """Which visible feature value carries which hidden property, and nothing else is random."""

    def __init__(self, seed: int):
        rng = random.Random(f"laws {seed}")

        def spread(values: list[str], size: int) -> list[str]:
            drawn = values + [rng.choice(values) for _ in range(size - len(values))]
            rng.shuffle(drawn)
            return drawn

        self.hardness = spread(["soft", "hard", "brittle"], SHAPES)
        self.thermal = spread(["burns", "melts", "inert", "hardens"], COLOURS)
        self.nature = spread(["sticky", "porous", "edible", "plain"], SURFACES)
        self.toxic = rng.randrange(COLOURS)

    def hard(self, thing: Thing) -> str:
        if thing.surface == FIRED or thing.shape >= SHAPES:
            return "hard"
        return "soft" if thing.surface == SWOLLEN else self.hardness[thing.shape]

    def kind(self, thing: Thing) -> str:
        return self.nature[thing.surface] if thing.surface < SURFACES else "made"

    def apply(self, verb: str, a: Thing, b: Thing | None = None) -> tuple[Thing | None, Thing | None, str]:
        """What `a` and `b` become (None: used up) and the name of the law that acted ('' when none did)."""
        if verb == "strike":  # `a` is the tool, `b` is struck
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
        if self.kind(a) == "edible":
            return a._replace(surface=COOKED), None, "cook"
        if a.surface == SWOLLEN:
            return a._replace(surface=self.nature.index("porous")), None, "dry"
        thermal = self.thermal[a.colour]
        if thermal == "burns" and a.surface != CHARRED:
            return a._replace(surface=CHARRED), None, "burn"
        if thermal == "melts" and a.shape != INGOT:
            return a._replace(shape=INGOT), None, "cast"
        if thermal == "hardens" and a.surface != FIRED:
            return a._replace(surface=FIRED), None, "fire once"
        return a, None, ""

    def feeds(self, thing: Thing) -> tuple[int, int]:
        """Strength given at once and damage that comes later, when `thing` is eaten."""
        if thing.surface == COOKED:
            return 35, 0
        if self.kind(thing) != "edible":
            return 0, 5
        return 25, 30 if thing.colour == self.toxic else 0


def random_thing(rng: random.Random, colours=range(COLOURS), shapes=range(SHAPES)) -> Thing:
    return Thing(rng.choice(list(colours)), rng.choice(list(shapes)), rng.randrange(SURFACES))
