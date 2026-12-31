"""The second learner: the same body and habits, another way of holding what it saw, and two opinions to steer by.

Its model is a logistic regression over the feature values of the inputs (which effect, if any, will come about), so a
value that brought an effect about once counts for every other thing that carries it. Where this model and the first
learner's tree disagree about an act never tried, the act is worth trying (query by committee). At the exam it takes
the chain it is surest of, not the first one it finds. It knows what the first learner knows about the form of laws,
no more.
"""

import math
import random

from .agents import Explorer
from .bench import operations
from .model import Model, merge

EPOCHS, RATE, DECAY = 15, 0.5, 0.02


def quiet(description: tuple) -> bool:
    """Whether what was seen can be told as 'nothing changed'."""
    return all(slot is not None and all("same" in ways for ways in slot) for slot in description)


def carried_out(inputs: tuple, effect: tuple) -> tuple:
    """What the inputs become under `effect` (a description as `model.describe` gives it)."""
    after = []
    for slot, ways_of in enumerate(effect):
        if ways_of is None:
            after.append(None)
            continue
        values = []
        for f, ways in enumerate(ways_of):
            if "same" in ways:
                values.append(inputs[slot][f])
            elif "other" in ways:
                values.append(inputs[1 - slot][f])
            else:
                values.append(next(way for way in ways if isinstance(way, int)))
        after.append(type(inputs[slot])(*values))
    return tuple(after)


def effects_of(samples: list) -> tuple[list, list]:
    """The distinct effects that explain all changes seen, and for each sample which it was (0: nothing)."""
    effects: list = []
    changed = sorted((d for _, d in samples if not quiet(d)),
                     key=lambda d: sum(len(ways) for slot in d if slot is not None for ways in slot))
    for description in changed:
        for number, effect in enumerate(effects):
            joined = merge(effect, description)
            if joined is not None:
                effects[number] = joined
                break
        else:
            effects.append(description)
    labels = [0 if quiet(d) else 1 + next(n for n, e in enumerate(effects) if merge(e, d) is not None)
              for _, d in samples]
    return effects, labels


def shares(weights: dict, keys: list, classes: int) -> list[float]:
    score = [0.0] * classes
    for key in keys:
        if key in weights:
            for c, weight in enumerate(weights[key]):
                score[c] += weight
    return softened(score)


def softened(score: list[float]) -> list[float]:
    """The shares of these scores."""
    top, exp = max(score), math.exp
    raised = [exp(s - top) for s in score]
    whole = sum(raised)
    return [r / whole for r in raised]


class Logistic(Model):
    def _fit(self, verb: str):
        samples = list(self.seen[verb].items())
        effects, labels = effects_of(samples)
        rows = [([*enumerate(flat), None], label) for (flat, _), label in zip(samples, labels, strict=True)]
        classes, weights, rng = len(effects) + 1, {}, random.Random(0)
        for epoch in range(EPOCHS):
            rate = RATE / (1 + 0.05 * epoch)
            rng.shuffle(rows)
            for keys, label in rows:
                share = shares(weights, keys, classes)
                for key in keys:
                    weight = weights.setdefault(key, [0.0] * classes)
                    for c in range(classes):
                        weight[c] += rate * ((c == label) - share[c] - DECAY * weight[c])
        return effects, weights

    def _predict(self, verb, a, b):
        inputs = (a,) if b is None else (a, b)
        if verb not in self.seen:
            return a, b, "", 0.0
        flat = tuple(v for thing in inputs for v in thing)
        if flat in self.seen[verb]:
            description = self.seen[verb][flat]
            after = inputs if quiet(description) else carried_out(inputs, description)
            return after[0], after[1] if b is not None else None, "", 0.97
        if verb not in self._trees:
            self._trees[verb] = self._fit(verb)
        effects, weights = self._trees[verb]
        share = shares(weights, [*enumerate(flat), None], len(effects) + 1)
        best = max(range(len(share)), key=share.__getitem__)
        after = inputs if best == 0 else carried_out(inputs, effects[best - 1])
        met = {(i, v) for seen in self.seen[verb] for i, v in enumerate(seen)}
        known = sum(literal in met for literal in enumerate(flat)) / len(flat)
        return after[0], after[1] if b is not None else None, "", known * share[best]


class Second(Explorer):
    def __init__(self, seed: int, **kinds):
        super().__init__(seed, **kinds)
        self.model, self.other = Logistic(), Model()

    def note(self, verb, old, new):
        self.model.note(verb, old, new)
        self.other.note(verb, old, new)

    def act(self, senses):
        if senses["day"] != self.day and not self.memory:
            self.other = Model()
            self.day, self.model, self.food = senses["day"], Logistic(), {}
        return super().act(senses)

    def novelty(self, operation, bag):
        base = super().novelty(operation, bag)
        verb, *slots = operation
        if self.goals == "chance" or base == 0.0:
            return base
        inputs = [bag[s] for s in slots]
        return base + 0.6 * (self.apply(verb, *inputs)[:2] != self.other.predict(verb, *inputs)[:2])

    def restore(self, kept):
        super().restore(kept)
        mine = Logistic()
        mine.seen, mine.met = self.model.seen, self.model.met
        self.model = mine

    def chains(self, things, target, depth):
        """(chance, first operation) of every chain of at most `depth` acts that the model says reaches the target."""
        stack, best = [(tuple(things), 1.0, None, 0)], {}
        while stack:
            bench, chance, first, done = stack.pop()
            for operation in operations(bench, self.acts):
                after = list(bench)
                if len(operation) == 2:
                    verb, one = operation
                    outcome = self.apply(verb, bench[one])
                    after[one] = outcome[0]
                else:
                    verb, one, two = operation
                    outcome = self.apply(verb, bench[one], bench[two])
                    after[one], after[two] = outcome[0], outcome[1]
                after = tuple(after)
                if after == bench:
                    continue
                likely, start = chance * outcome[3], first or operation
                if target in after:
                    yield likely * 0.85**done, start  # of equal chances the shorter chain
                elif done + 1 < depth and likely > best.get(after, 0.05):
                    best[after] = likely
                    stack.append((after, likely, start, done + 1))

    def forecast(self, things, target):
        return max((chance for chance, _ in self.chains(things, target, 3)), default=0.05)

    def attempt(self, things, target, left):
        found = max(self.chains(things, target, min(left, 3)), default=None, key=lambda c: c[0])
        if found:
            return found[1]
        return max(operations(things, self.acts), key=lambda o: (self.novelty(o, things), self.exam_rng.random()))
