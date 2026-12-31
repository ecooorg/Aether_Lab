"""The third learner: it grew up on other islands and learned there where to look.

From its childhood (`childhood.py`, `childhood.json`) it carries one number for every feature of the inputs of every
act, and one for every pair of features across the two things of a two-handed act: how much that feature decides what
comes of the act. The numbers were chosen by its own forecast errors on islands with other laws. It carries no law, no
effect and nothing about the island it wakes on. The model weighs what it sees by these numbers, and its curiosity asks
only about features that count. Everything else is the second learner.
"""

import json
import random
from pathlib import Path

from .model import Model
from .second import DECAY, EPOCHS, RATE, Logistic, Second, carried_out, effects_of, quiet, softened

CHILDHOOD = Path(__file__).with_name("childhood.json")


def read_scale(path: Path = CHILDHOOD) -> dict[str, dict[tuple, float]]:
    """verb -> {(feature,) or (feature of the first, feature of the second): how much it counts}."""
    return {verb: {tuple(key): value for key, value in pairs}
            for verb, pairs in json.loads(path.read_text(encoding="utf-8"))["scale"].items()}


SCALE = read_scale()


def keys_of(flat: tuple, scale: dict) -> list[tuple]:
    """(literal, how much it counts) for every literal of these inputs that counts at all."""
    keys = [((i, value), scale.get((i,), 1.0)) for i, value in enumerate(flat)]
    if len(flat) == 6:
        keys += [((i, j, flat[i], flat[j]), scale.get((i, j), 0.0)) for i in range(3) for j in range(3, 6)]
    return [(key, weight) for key, weight in keys if weight] + [(None, 1.0)]


def weighed(weights: dict, keys: list, classes: int) -> list[float]:
    score = [0.0] * classes
    for key, size in keys:
        row = weights.get(key)
        if row is not None:
            for c, weight in enumerate(row):
                score[c] += size * weight
    return softened(score)


def fit(samples: list, scale: dict) -> tuple[list, dict]:
    """The regression of the second learner with inputs of unequal size."""
    effects, labels = effects_of(samples)
    rows = [(keys_of(flat, scale), label) for (flat, _), label in zip(samples, labels, strict=True)]
    classes, weights, rng = len(effects) + 1, {}, random.Random(0)
    for epoch in range(EPOCHS):
        rate = RATE / (1 + 0.05 * epoch)
        rng.shuffle(rows)
        for keys, label in rows:
            wrong = [(c == label) - share for c, share in enumerate(weighed(weights, keys, classes))]
            for key, size in keys:
                weight = weights.get(key)
                if weight is None:
                    weight = weights[key] = [0.0] * classes
                for c, off in enumerate(wrong):
                    weight[c] += rate * (size * off - DECAY * weight[c])
    return effects, weights


class Raised(Logistic):
    def __init__(self, scale: dict | None = None):
        super().__init__()
        self.scale = scale or SCALE
        self.asked: dict[str, set] = {}  # verb -> the literals that count and were already tried
        self._counted: dict = {}  # (verb, inputs) -> (the sizes it was told by, what `counting` gave, its sum)

    def _fit(self, verb):
        return fit(list(self.seen[verb].items()), self.scale[verb])

    def _predict(self, verb, a, b):
        inputs = (a,) if b is None else (a, b)
        flat = tuple(value for thing in inputs for value in thing)
        if verb not in self.seen or flat in self.seen[verb]:
            return super()._predict(verb, a, b)
        if verb not in self._trees:
            self._trees[verb] = self._fit(verb)
        effects, weights = self._trees[verb]
        keys = keys_of(flat, self.scale[verb])
        share = weighed(weights, keys, len(effects) + 1)
        best = max(range(len(share)), key=share.__getitem__)
        after = inputs if best == 0 else carried_out(inputs, effects[best - 1])
        known = sum(size for key, size in keys if key and key in weights) / sum(size for key, size in keys if key)
        return after[0], after[1] if b is not None else None, "", known * share[best]

    def counting(self, verb: str, flat: tuple) -> list[tuple]:
        """What there is to ask about these inputs: single literals for one thing, pairs across the things for two."""
        return self._counting(verb, flat)[1]

    def _counting(self, verb: str, flat: tuple) -> tuple:
        """Told once for each inputs: a fifth of a life and more went into telling it again. Nobody changes the list."""
        scale = self.scale[verb]
        told = self._counted.get((verb, flat))
        if told is None or told[0] is not scale:  # another table of sizes was taken up: tell it anew
            if len(flat) == 3:
                asked = [((i, flat[i]), scale.get((i,), 0.0)) for i in range(3)]
            else:
                asked = [((i, j, flat[i], flat[j]),
                          scale.get((i, j), 0.0) + scale.get((i,), 0.0) * scale.get((j,), 0.0))
                         for i in range(3) for j in range(3, 6)]
            asked = [(key, size) for key, size in asked if size]
            told = self._counted[verb, flat] = (scale, asked, sum(size for _, size in asked))
        return told

    def uncovered(self, verb, *things):
        _, keys, whole = self._counting(verb, tuple(value for thing in things for value in thing))
        met = self.asked.get(verb, ())
        return sum([size for key, size in keys if key not in met]) / whole

    def note(self, verb, before, after):
        surprise = super().note(verb, before, after)
        flat = tuple(value for thing in before for value in thing)
        self.asked.setdefault(verb, set()).update(key for key, _ in self.counting(verb, flat))
        return surprise

    def recall(self, seen: dict, met: dict):
        """Take over these observations in place of the own ones."""
        self.seen, self.met = seen, met
        self.asked = {verb: {key for flat in flats for key, _ in self.counting(verb, flat)}
                      for verb, flats in seen.items()}
        self._trees.clear()
        self._cache.clear()
        return self


class Third(Second):
    def __init__(self, seed: int, **kinds):
        super().__init__(seed, **kinds)
        self.model = Raised()

    def act(self, senses):
        if senses["day"] != self.day and not self.memory:  # the day is forgotten, the childhood is not
            self.day, self.model, self.other, self.food = senses["day"], Raised(), Model(), {}
        return super().act(senses)

    def restore(self, kept):
        super().restore(kept)
        self.model = Raised().recall(self.model.seen, self.model.met)


__all__ = ["CHILDHOOD", "SCALE", "Raised", "Third", "carried_out", "fit", "keys_of", "quiet", "read_scale", "weighed"]
