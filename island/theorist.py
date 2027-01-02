"""The theorist: the workshop's learner (`ideas.py`) with theories of its island (`theory.py`) in place of weights.

What an act never tried will do is told by its theories together. They also give it questions of its own: an act is
worth trying where they differ, and where the best of them foretells something for a thing unlike any it was tried on. A
thing that is half of such an experiment is worth carrying. A law not put to the test for a day is worth one act on the
way, and what was seen before a law changed is no longer believed.

`theorist.<switches of ideas.py>`, such as `theorist.hard+hunger+hindsight`. Switches of its own, each on trial:

check     A plan is believed half as much for each step of which the regression it grew up with (`hindsight.py`) says
          something else. On day 1 a guessed step came true in 96% of cases where the two agreed, in 58% where not.
dispute   An act of which the two say different things is a question worth asking.
reader    A plan is believed as far as the reader (`reader.py`), taught on many made-up worlds, believes each step
          never tried. Its weights: `reader.npz`, or the file named by the environment variable `AETHER_READER`.
blend     What an act never tried will do is told by the theories and the reader together, each with half the say.
pairs     Two values, one of each thing, that were never together where nothing else happened are a question: a law may
          join them, and where another law spoke first this one was not heard.
many      Twice as many theories are thought out anew at night, and twice as many are kept.

Written by the assistant (outside work).
"""

import os
from pathlib import Path

from .finder import EVEN, Finder
from .hindsight import surest
from .ideas import OLD, Asking, Ideas, flat_of
from .physics import VERBS
from .second import carried_out, quiet
from .theory import ANEW, CHAINS, SURE, Theories

UNSURE, UNLIKE = 2.0, 1.2  # what a question is worth when the theories say nothing, and for a thing unlike all tried
CARRY = 1.5  # and how much of that the things it needs are worth
TEST = 0.46  # a law to be tested again: just above what is worth an act
NEAR = 12  # things lying about that are thought of as the other half of an experiment
HALVED = 0.5  # with `check`: 0.3 to 0.9 did alike
PAIRS = 1.0  # with `pairs`: an act of which no such pair was ever heard
DISPUTED = 1.0  # with `dispute`, as much as an act of which the theories say nothing sure by half
OWN = frozenset({"blend", "check", "dispute", "many", "pairs", "reader"})
READER = "AETHER_READER"
WEIGHTS = Path(__file__).with_name("reader.npz")  # taught on made-up worlds alone (`reader_net.py`)
MATTERS = 0.05  # a feature that childhood found to count more than this may matter


def required() -> str:
    path = os.environ.get(READER) or str(WEIGHTS)
    if not Path(path).exists():
        raise ValueError(f"the switches reader and blend need weights: {WEIGHTS.name} or the file named by {READER}")
    return path


class Reasoning(Asking):
    def __init__(self, scale=None):
        super().__init__(scale)
        self.theories = Theories()
        self._view = None
        self.blend = False
        self._read = None  # the memory as the reader read it, until the memory changes
        self._heard: dict = {}  # act -> (the cases it was read from, pairs of values that stood together in vain)
        self._matter: dict = {}  # (act, number of things) -> (the scale it was read from, the places that may matter)

    def view(self):
        if self._view is None:
            self._view = self.theories.revise(self.seen)
        return self._view

    def note(self, verb, before, after):
        flat = flat_of(before)
        had = self.seen.get(verb, {}).get(flat)
        surprise = super().note(verb, before, after)
        self.order.pop((verb, flat), None)
        self.order[verb, flat] = None
        if had != self.seen[verb][flat]:  # the theories read all acts together
            self._view = self._read = None
            self._cache.clear()
        return surprise

    def recall(self, seen, met):
        self._view = self._read = None
        return super().recall(seen, met)

    def read(self, verb: str, things: tuple) -> dict:
        """outcome -> the share that the reader gives it, for an act never tried."""
        key = (verb, *things, "read")
        if key not in self._cache:
            from .reader import Held, weights_of

            if self._read is None:
                self._read = Held(weights_of(required()), self.context())
            numbers, shares = self._read.shares(verb, [flat_of(things)])
            out: dict = {}
            for number, share in zip(numbers, shares[0].tolist(), strict=False):
                effect = self._read.effects[number][1]
                after = tuple(things) if effect is None else carried_out(tuple(things), effect)
                out[after] = out.get(after, 0.0) + share
            self._cache[key] = out
        return self._cache[key]

    def ponder(self):
        if any(verb in VERBS for verb in self.seen):
            self.view()
            self._view = self.theories.begin_anew()
            self._cache.clear()

    def counting_places(self, verb: str, things: int) -> list:
        size, out = self.scale[verb], []
        known = self._matter.get((verb, things))
        if known and known[0] is size:
            return known[1]
        for side in range(things):
            own = range(3 * side, 3 * side + 3)
            out.append([p for p in own if size.get((p,), 0.0) > MATTERS
                        or any(s > MATTERS and len(key) == 2 and p in key for key, s in size.items())] or list(own))
        self._matter[verb, things] = size, out
        return out

    def unlike(self, verb: str, things) -> float:
        if verb not in self.seen or verb not in VERBS:
            return 0.0
        return self.view().unlike(verb, flat_of(things), self.counting_places(verb, len(things)))

    def unheard(self, verb: str, things) -> float:
        """The share of the pairs of values, one of each thing, that never stood together in an act that did nothing."""
        if verb not in self.seen or verb not in VERBS or len(things) != 2:
            return 0.0
        cases = self.seen[verb]
        heard = self._heard.get(verb)
        if heard is None or heard[0] != (len(cases), next(reversed(cases), None)):
            pairs = {(p, flat[p], q, flat[q]) for flat, told in cases.items() if quiet(told)
                     for p in range(3) for q in range(3, 6)}
            heard = self._heard[verb] = (len(cases), next(reversed(cases), None)), pairs
        flat, (one, two) = flat_of(things), self.counting_places(verb, 2)
        asked = [(p, flat[p], q, flat[q]) for p in one for q in two]
        return sum(pair not in heard[1] for pair in asked) / len(asked)

    def disputed(self, verb: str, things: tuple) -> bool:
        """Do the theories and the regression say different things of an act never tried?"""
        a, b = things if len(things) == 2 else (*things, None)
        if verb not in self.seen or verb not in VERBS or self.tried(verb, *things):
            return False
        key = (verb, a, b, "disputed")
        if key not in self._cache:
            self._cache[key] = self.predict(verb, a, b)[:2] != super()._predict(verb, a, b)[:2]
        return self._cache[key]

    def _predict(self, verb, a, b):
        inputs = (a,) if b is None else (a, b)
        flat = flat_of(inputs)
        if verb not in self.seen or verb not in VERBS or (
                flat in self.seen[verb] and not self.view().stale(verb, flat)):
            return super()._predict(verb, a, b)
        told = self.view().outcomes(verb, flat)
        if self.blend:
            read = self.read(verb, inputs)
            told = {after: 0.5 * told.get(after, 0.0) + 0.5 * read.get(after, 0.0) for after in {**told, **read}}
        best = max(told, key=told.__getitem__)
        return best[0], best[1] if b is not None else None, "", told[best] * (1 - 0.3 * self.unlike(verb, inputs))


class Theorizing:
    """Before `Ideas` or a learner made from it."""

    def __init__(self, seed: int, parts=(), **kinds):
        self.own = OWN & frozenset(parts)
        if self.own & {"blend", "reader"}:
            required()
        super().__init__(seed, frozenset(parts) - OWN, **kinds)

    def fresh(self):
        model = Reasoning(self.scale)
        if "many" in self.own:
            model.theories = Theories(2 * CHAINS, 2 * ANEW)
        model.eclipse, model.blend = "eclipse" in self.parts, "blend" in self.own
        return model

    def _begin(self):
        self.tested_law: dict = {}  # (act, place, value) -> when an act last put it to the test
        super()._begin()

    def _hold(self, seen, met):
        theories = getattr(self.model, "theories", None)
        super()._hold(seen, met)
        if theories:
            self.model.theories = theories

    def keep(self):
        """What it holds is its memory and what it makes of it: both are kept and both come back."""
        view = self.model.view() if self.model.seen else None
        return (*super().keep(), self.model.theories.keep(), view)

    def restore(self, kept):
        theories = self.model.theories
        super().restore(kept)
        theories.restore(kept[3])
        self.model.theories, self.model._view = theories, kept[4]

    def sleep(self):
        """At night it thinks its theories over, whoever chose its goals by day."""
        self.model.ponder()
        self._worth, self.missteps = {}, None
        super().sleep()

    def question(self, verb, inputs) -> float:
        """What an act never tried would say about its theories."""
        if self.model.tried(verb, *inputs):
            return 0.0
        return self.open(verb, inputs)

    def open(self, verb, inputs) -> float:
        return UNSURE * max(0.0, SURE - self.apply(verb, *inputs)[3]) + UNLIKE * self.model.unlike(
            verb, inputs) + (PAIRS * self.model.unheard(verb, inputs) if "pairs" in self.own else 0.0) + (
            DISPUTED if "dispute" in self.own and self.model.disputed(verb, inputs) else 0.0)

    def reckoned(self, things, target):
        own = super().reckoned(things, target)
        chain = surest(self, things, target) if self.own & {"check", "reader"} else None
        for verb, inputs, outcome in chain or ():
            if verb not in VERBS or verb not in self.model.seen or self.model.tried(verb, *inputs):
                continue
            if "check" in self.own and self.model.disputed(verb, inputs):
                own *= HALVED
            if "reader" in self.own:
                own *= max(0.01, self.model.read(verb, tuple(inputs)).get(tuple(outcome[:len(inputs)]), 0.0))
        return own

    def worth(self, verb, inputs):
        own = super().worth(verb, inputs)
        return own if self.goals == "chance" else own + self.open(verb, inputs)

    def interest(self, thing, bag=()):
        score = super().interest(thing, bag)
        if self.goals == "chance":
            return score
        best = max(self.question(verb, (thing,)) for verb in ("heat", "wet"))
        held = [other for other in bag if other is not None and other != thing]
        about = [label[1] for label in self.map.values() if label[0] == "thing" and label[1] != thing][:NEAR]
        for share, others in ((1.0, held), (0.5, about)):
            for other in others:
                for verb in ("strike", "combine"):
                    best = max(best, share * self.question(verb, (thing, other)),
                               share * self.question(verb, (other, thing)))
        return score + CARRY * best

    def note(self, verb, old, new):
        super().note(verb, old, new)
        if self.goals != "chance" and verb in VERBS:
            for asked in self.model.view().deciding(verb, flat_of(old)):
                self.tested_law[asked] = self.now

    def novelty(self, operation, bag):
        worth = super().novelty(operation, bag)
        verb, *slots = operation
        inputs = tuple(bag[slot] for slot in slots)
        if self.goals == "chance" or verb not in VERBS or not self.model.tried(verb, *inputs):
            return worth
        flat, view = flat_of(inputs), self.model.view()
        if view.stale(verb, flat):
            return 1.0 + UNSURE * (SURE - self.apply(verb, *inputs)[3])
        if any(self.now - self.tested_law.get(asked, 0) > OLD for asked in view.deciding(verb, flat)):
            return max(worth, TEST)
        return worth


class Theorist(Theorizing, Ideas):
    pass


class Pathfinder(Theorizing, Finder):
    """The theorist with the finder's ways (`finder.py`): it tries unknown places and takes up the acts they offer. Of
    the acts of its childhood it thinks in theories and with the reader, of an act it met here by the regression."""

    def fresh(self):
        model = super().fresh()
        model.scale = {**model.scale, **{act: EVEN for act in self.acts if act not in VERBS}}
        return model
