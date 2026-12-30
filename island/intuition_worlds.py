"""Made-up lives the intuition network learns from (step 1.12). The laws are used here, never by a learner.

Worlds for training are drawn from seeds no island of a judge ever has.
"""

import random

from .intuition import ONE_HANDED, asked, distinct
from .physics import Laws, Thing

FIRST_WORLD = 10_000_000  # training worlds start here
WEIGHTS = {"strike": 0.37, "combine": 0.44, "heat": 0.13, "wet": 0.06}  # shares of an agent's own acts


def acts(rng: random.Random, seed: int) -> list:
    """A made-up life on the world `seed`: (verb, before, after) of acts on a changing heap of things."""
    laws, count = Laws(seed), rng.randrange(40, 360)
    pairs = rng.sample([(c, s) for c in range(5) for s in range(4)], 14)
    heap = [Thing(*rng.choice(pairs), rng.randrange(5)) for _ in range(36)]
    heap += [Thing(rng.randrange(5), rng.randrange(4), rng.randrange(5)) for _ in range(3)]
    cave = rng.randrange(count) if rng.random() < 0.6 else None
    swap = rng.randrange(count // 3, count) if rng.random() < 0.3 else None
    verbs, weights = list(WEIGHTS), list(WEIGHTS.values())
    log, met = [], set()
    for step in range(count):
        if step == cave:
            heap += [Thing(5, rng.randrange(4), rng.randrange(5)) for _ in range(6)]
        if step == swap:
            values = laws.thermal
            first = rng.randrange(len(values))
            other = rng.choice([i for i, v in enumerate(values) if v != values[first]])
            values[first], values[other] = values[other], values[first]
        verb = rng.choices(verbs, weights)[0]
        for _ in range(4):  # a curious agent mostly tries what it has not tried
            before = tuple(rng.sample(heap, 1 if verb in ONE_HANDED else 2))
            if (verb, before) not in met:
                break
        met.add((verb, before))
        after = laws.apply(verb, *before)[: len(before)]
        log.append((verb, before, after))
        heap += [new for new in after if new is not None and new not in before]
        while len(heap) > 80:
            heap.pop(rng.randrange(len(heap)))
    return log


def episode(rng: random.Random, queries: int = 24) -> dict:
    """One training question: a first part of a made-up life and some later acts of it."""
    while True:
        items = distinct(acts(rng, rng.randrange(FIRST_WORLD, 2 * 10**9)))
        cut = rng.randrange(6, len(items) - 3) if len(items) > 12 else 0
        if cut:
            rest = items[cut:]
            return asked(items[:cut], rng.sample(rest, min(queries, len(rest))))
