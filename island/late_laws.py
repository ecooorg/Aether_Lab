"""The far island's laws and one more, whose effect comes days after its cause.

A natural thing buried in the pit comes up on the shelf two days later with its surface ripened. Each of the four
natural surfaces of a season ripens into its own of four ripe surfaces; which into which is drawn for every season.
Colour and shape stay. The other laws of the island are those of `far_laws.py`, drawn the same way for the same seed.
"""

import random

from .far_laws import FAR_VERBS, SURFACES, SURFACES_EACH, TANNED, FarLaws, Thing, shuffled

RIPE = tuple(range(TANNED + 1, TANNED + 1 + SURFACES_EACH))
LATE_VERBS = (*FAR_VERBS, "ripen")


class LateLaws(FarLaws):
    def __init__(self, seed: int):
        super().__init__(seed)
        rng = random.Random(f"late laws {seed}")
        self.ripens: dict[int, int] = {}
        for surfaces in self.surfaces:
            self.ripens.update(zip(surfaces, shuffled(rng, RIPE), strict=True))

    def apply(self, verb: str, a: Thing, b: Thing | None = None) -> tuple[Thing | None, Thing | None, str]:
        if verb != "ripen":
            return super().apply(verb, a, b)
        if a.surface < SURFACES:
            return a._replace(surface=self.ripens[a.surface]), None, "ripen"
        return a, None, ""


__all__ = ["LATE_VERBS", "RIPE", "LateLaws"]
