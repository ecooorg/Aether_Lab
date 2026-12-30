"""What the intuition network reads and is asked (step 1.12; rule: Aether, docs/IDEAS.md section 9). Pure Python.

An observation is one distinct act: the verb, what was used, and which effect of that verb it showed. The network is
asked which of the effects seen so far a new act will have, exactly as the regression of `third.py` is, and both are
counted as `childhood.surprise` counts. Made-up lives to learn from are in `intuition_worlds.py`.
"""

from .model import describe, merge
from .physics import VERBS
from .second import effects_of, quiet

VALUES = 9  # surfaces are the widest feature
SLOT = 2 + 3 * (2 + VALUES)  # present, gone; for each feature: same, other, the fixed value
WIDTH = 2 * SLOT
ONE_HANDED = ("heat", "wet")


def encoded(effect: tuple) -> list[int]:
    """Which of the WIDTH bits of a description (or of an effect that explains several) are set."""
    on = []
    for slot, ways_of in enumerate(effect):
        base = slot * SLOT
        on.append(base)
        if ways_of is None:
            on.append(base + 1)
            continue
        for f, ways in enumerate(ways_of):
            start = base + 2 + f * (2 + VALUES)
            for way in ways:
                on.append(start if way == "same" else start + 1 if way == "other" else start + 2 + way)
    return on


def nothing(verb: str) -> list[int]:
    """The bits of 'nothing changes', the first candidate of every verb."""
    slots = 1 if verb in ONE_HANDED else 2
    return [bit for s in range(slots) for bit in (s * SLOT, *(s * SLOT + 2 + f * (2 + VALUES) for f in range(3)))]


def distinct(log: list) -> list[tuple]:
    """(verb, flat inputs, description) of every distinct act of a log of (verb, before, after), newest last."""
    last: dict = {}
    for verb, old, new in log:
        key = (verb, tuple(value for thing in old for value in thing))
        last.pop(key, None)
        last[key] = describe(old, new)
    return [(verb, flat, seen) for (verb, flat), seen in last.items()]


def label_of(effects: list, seen: tuple) -> int | None:
    """0: nothing; else the first effect that explains what was seen; None: no effect of the context does."""
    if quiet(seen):
        return 0
    return next((1 + n for n, effect in enumerate(effects) if merge(effect, seen) is not None), None)


def asked(context: list, queries: list) -> dict:
    """Context and queries in numbers: observations with their label, the candidates of every verb, the questions."""
    effects, observed = {}, [0] * len(context)
    for verb in VERBS:
        places = [n for n, item in enumerate(context) if item[0] == verb]
        effects[verb], labels = effects_of([context[n][1:] for n in places])
        for n, label in zip(places, labels, strict=True):
            observed[n] = label
    candidates = [[nothing(verb), *(encoded(effect) for effect in effects[verb])] for verb in VERBS]
    return {
        "context": [(VERBS.index(verb), flat, observed[n], encoded(seen))
                    for n, (verb, flat, seen) in enumerate(context)],
        "candidates": candidates,
        "queries": [(VERBS.index(verb), flat, label_of(effects[verb], seen)) for verb, flat, seen in queries],
    }
