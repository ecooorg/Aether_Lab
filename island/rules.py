"""A small language of the agent's own behaviour (Owner, 31.12.2026: a narrow proposer inside the agent).

Four places where the agent chose by a hand-written rule are now told by an expression that can be changed:

worth   what an untried act is worth to its curiosity (`own`: as written by hand)
again   what asking a tried act once more is worth (as written: nothing)
weight  how many extra times a remembered act counts when laws are drawn from the memory (as written: none)
drop    whether the older records that a new observation contradicts are forgotten (above 0.5: yes; as written: no)

Beside what belongs to one place, a rule may see the agent itself: `NOW`.

An expression is ["f", feature], ["c", number] or [operation, expression, expression]. Nothing of it is run as code.
With `DEFAULT` the agent behaves exactly as without this file. `rulesmith.py` proposes new expressions and learns from
what they did.
"""

import json
import math
import random
from pathlib import Path

from .ideas import OLD, Asking, Ideas, flat_of, mark, steady_fit
from .model import describe
from .second import merge, quiet
from .third import fit

NOW = ("strength", "day", "missed", "fresh")  # strength, day, late errors, new contradiction
SLOTS = {
    "worth": ("own", "uncovered", "unsure", "changes", "disagree", "lone", "support", "suspected", "fed", *NOW),
    "again": ("age", "stirred", "shaken", "sure", "support", "suspected", *NOW),
    "weight": ("recency", "loud", "young", "shaken", "silent", *NOW),
    "drop": ("silent", "shaken", *NOW),
}
DEFAULT = {"worth": ["f", "own"], "again": ["c", 0.0], "weight": ["c", 0.0], "drop": ["c", 0.0]}
OPS = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b, "mul": lambda a, b: a * b, "min": min, "max": max,
       "gt": lambda a, b: 1.0 if a > b else 0.0}
NUMBERS = (-1.0, 0.0, 0.25, 0.5, 1.0, 2.0, 4.0)
LIMITS = {"worth": 100.0, "again": 10.0, "weight": 4.0, "drop": 1.0}
SIZE = 15  # nodes of one expression at most
SETS = Path(__file__).with_name("rulesets")


def value(expr: list, seen: dict) -> float:
    if expr[0] == "c":
        return float(expr[1])
    if expr[0] == "f":
        return float(seen[expr[1]])
    out = OPS[expr[0]](value(expr[1], seen), value(expr[2], seen))
    return out if math.isfinite(out) else 0.0


def size(expr: list) -> int:
    return 1 if expr[0] in "cf" else 1 + size(expr[1]) + size(expr[2])


def check(rules: dict) -> list[str]:
    faults = []
    for slot, expr in rules.items():
        if slot not in SLOTS:
            faults.append(f"no such place: {slot}")
            continue
        walk = [expr]
        while walk:
            node = walk.pop()
            if node[0] == "f" and node[1] in SLOTS[slot]:
                continue
            if node[0] == "c" and isinstance(node[1], int | float):
                continue
            if node[0] in OPS and len(node) == 3:
                walk += node[1:]
                continue
            faults.append(f"{slot}: {node!r}")
        if not faults and size(expr) > SIZE:
            faults.append(f"{slot}: too long")
    return faults


def _leaf(slot: str, dice: random.Random) -> list:
    return ["f", dice.choice(SLOTS[slot])] if dice.random() < 0.7 else ["c", dice.choice(NUMBERS)]


def _places(expr: list, path: tuple = ()) -> list[tuple]:
    if expr[0] in "cf":
        return [path]
    return [path, *_places(expr[1], (*path, 1)), *_places(expr[2], (*path, 2))]


def _put(expr: list, path: tuple, new) -> list:
    if not path:
        return new(expr)
    out = list(expr)
    out[path[0]] = _put(expr[path[0]], path[1:], new)
    return out


def _change(slot: str, dice: random.Random):
    def new(node: list) -> list:
        how = dice.random()
        term = ["mul", ["c", dice.choice(NUMBERS)], _leaf(slot, dice)]
        if how < 0.35:  # one term more
            return [dice.choice(("add", "add", "sub", "max")), node, term]
        if how < 0.55:  # the old value counts only as far as something holds
            return [dice.choice(("mul", "min")), node, _leaf(slot, dice)]
        if how < 0.7 and node[0] not in "cf":  # one branch less
            return node[dice.choice((1, 2))]
        if how < 0.85:
            return [dice.choice(tuple(OPS)), _leaf(slot, dice), _leaf(slot, dice)]
        return _leaf(slot, dice)

    return new


def mutate(rules: dict, dice: random.Random) -> dict:
    """One or two changes of one or two places; never longer than `SIZE`."""
    out = dict(rules)
    for _ in range(dice.choice((1, 1, 2))):
        slot = dice.choice(tuple(SLOTS))
        for _ in range(20):
            made = _put(out[slot], dice.choice(_places(out[slot])), _change(slot, dice))
            if made != out[slot] and size(made) <= SIZE:
                out[slot] = made
                break
    return out


def load(name: str) -> dict:
    """`<file>-<number>`: one set of rules out of a kept round in `rulesets/`."""
    file, _, number = name.rpartition("-")
    if not (file.isascii() and file.replace("-", "").isalnum() and number.isdigit()):
        raise ValueError(f"not the name of a rule set: {name!r}")
    rules = DEFAULT | json.loads((SETS / f"{file}.json").read_text(encoding="utf-8"))["rules"][int(number)]
    if check(rules):
        raise ValueError(f"{name}: {check(rules)}")
    return rules


class Weighed(Asking):
    """The model of the agent, in which a rule says how much each remembered act counts."""

    weigh = None

    def _fit(self, verb):
        items = list(self.seen[verb].items())
        more = []
        for n, (flat, told) in enumerate(items):
            more += (self.weigh(verb, flat, told, (n + 1) / len(items)) if self.weigh else 0) * [(flat, told)]
        if not more:
            return super()._fit(verb)
        more += 2 * [(flat, told) for flat, told in items if (verb, flat) in self.loud]
        more += 2 * [(flat, told) for flat, told in items if (verb, flat) in self.young]
        even, calm = self.manner.get(verb, (self.even, self.calm))
        if even or calm:
            return steady_fit(items + more, self.scale[verb], even, calm)
        return fit(items + more, self.scale[verb])


class Ruled(Ideas):
    def __init__(self, seed: int, rules: dict, parts=(), **kinds):
        self.rules = DEFAULT | rules
        super().__init__(seed, parts, **kinds)

    def _begin(self):
        self.felt, self.contradicted_at = 1.0, None
        super()._begin()

    def act(self, senses):
        self.felt = min(1.0, max(0.0, senses["strength"] / 100))
        return super().act(senses)

    def _now(self, verb) -> dict:
        return {
            "strength": self.felt, "day": min(1.0, max(0, self.day or 0) / 7), "missed": self.missed.get(verb, 0.0),
            "fresh": self.contradicted_at is not None and self.now - self.contradicted_at <= OLD}

    def note(self, verb, old, new):
        had = self.model.seen.get(verb, {}).get(flat_of(old))
        if had is not None and merge(had, describe(old, new)) is None:
            self.contradicted_at = self.now
        if self.rules["drop"] != DEFAULT["drop"] and "revise" not in self.parts:
            seen = self._now(verb) | {"silent": quiet(describe(old, new)), "shaken": self.shaken}
            if self._told("drop", seen) > 0.5:
                self.refuted(verb, old, new)
        super().note(verb, old, new)

    def fresh(self):
        made = super().fresh()
        if type(made) is not Asking or self.rules["weight"] == DEFAULT["weight"]:
            return made
        model = Weighed(made.scale)
        model.eclipse, model.even, model.calm, model.intuit = made.eclipse, made.even, made.calm, made.intuit
        model.weigh = self._weight
        return model

    def _told(self, slot: str, seen: dict) -> float:
        return max(0.0, min(LIMITS[slot], value(self.rules[slot], seen)))

    def _weight(self, verb, flat, told, recency) -> int:
        return round(self._told("weight", {
            "recency": recency, "loud": (verb, flat) in self.model.loud, "young": (verb, flat) in self.model.young,
            "shaken": self.shaken, "silent": quiet(told), **self._now(verb)}))

    def worth(self, verb, inputs) -> float:
        own = super().worth(verb, inputs)
        if self.rules["worth"] == DEFAULT["worth"]:
            return own
        told, asked = self.apply(verb, *inputs), mark(self.model, verb, inputs)
        return self._told("worth", {
            "own": own, "uncovered": self.model.uncovered(verb, *inputs), "unsure": 1 - told[3],
            "changes": told[: len(inputs)] != inputs,
            "disagree": told[:2] != self.other.predict(verb, *inputs)[:2], "lone": self.support.get(asked, 0) == 1,
            "support": min(5, self.support.get(asked, 0)) / 5, "suspected": self.suspected(verb, flat_of(inputs)),
            "fed": min(4.0, (self.now - self.fed) / 200) / 4, **self._now(verb)})

    def novelty(self, operation, bag):
        out = super().novelty(operation, bag)
        if self.goals == "chance" or self.rules["again"] == DEFAULT["again"]:
            return out
        verb, *slots = operation
        inputs = tuple(bag[s] for s in slots)
        if not self.model.tried(verb, *inputs):
            return out
        asked = mark(self.model, verb, inputs)
        when = self.answered_at.get(asked)
        return out + self._told("again", {
            "age": 0.0 if when is None else 1.0 if when < 0 else min(3.0, (self.now - when) / OLD),
            "stirred": when is not None and when < self.stirred_at, "shaken": self.shaken,
            "sure": self.apply(verb, *inputs)[3], "support": min(5, self.support.get(asked, 0)) / 5,
            "suspected": self.suspected(verb, flat_of(inputs)), **self._now(verb)})
