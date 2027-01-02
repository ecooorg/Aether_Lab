"""Pieces of its own code that the agent may rewrite: each is a formula at one place of the theorist (`theorist.py`).

`PRESENT` holds the pieces as they stand; with them it lives exactly as without this file (a test compares the lives).
A rewritten piece may look at the signs of its place and at `NOW`, what it feels of its own state. The places:

share     how much of the say the reader has beside the theories about an act never tried (as written: half)
shown     whether a remembered case is shown to the reader at all (above 0.5: yes; as written: always)
trust     whether what it remembers of this very act still counts, or is thought out anew (above 0.5: it counts)
ask       what an act never tried is worth (as written: what the theorist makes of it, `own`)
again     what an act tried before is worth once more (as written: `own`)
want      how much it wants to have a thing that lies about or is carried (as written: `own`)
errand    the pathfinder only: what an act that exists only at a place is worth (as written: `own`)
lay       the pathfinder only: whether it goes to lay things at a spot it does not know (above 0.5: yes; as written: so)

The first three change what it believes and so what it answers; the others change what it does.

`own.<set>-<number>.<learner>` lives with the pieces of `piecesets/<set>.json`. A formula is ["f", sign], ["c", number],
["if", a, b, c] or [operation, a, b], and is never run as Python. What can be seen at a place was written by the
assistant; what is made of it, the program finds (`moments.py` tries it, `generation.py` decides).
"""

import json
import math
import random
from collections import defaultdict
from pathlib import Path

from .bench import operations
from .ideas import flat_of
from .model import describe
from .physics import TWO_HANDED, VERBS
from .second import carried_out, merge, quiet
from .theorist import NEAR, Reasoning, required
from .world import DAY

NOW = ("late", "shock", "day")  # its mean error of late with this act; how fresh its last surprise there; the day
SIGNS = {
    "share": ("told", "read", "same", "turned", "cases", *NOW),
    "shown": ("stale", "age", "since", "newer", "quiet", *NOW),
    "trust": ("stale", "age", "since", "other", "turned", *NOW),
    "ask": ("own", "unsure", "unlike", "differ", "changes", "turned", "cases", "unheard", "untested", "waited",
            *NOW),
    "again": ("own", "stale", "age", "since", "other", "turned", "untested", "waited", *NOW),
    "want": ("own", "untested", "waited", "held", "hour", *NOW),
    "errand": ("own", "uncovered", "rival", "cases", "news", "hour", *NOW),
    "lay": ("rival", "news", "hour", "offers", "laid", "day"),
}
ROAMING = ("errand", "lay")  # places that only the pathfinder has
PRESENT = {"share": ["c", 0.5], "shown": ["c", 1.0], "trust": ["if", ["gt", ["f", "stale"], ["c", 0.5]], ["c", 0.0],
                                                             ["c", 1.0]],
           "ask": ["f", "own"], "again": ["f", "own"], "want": ["f", "own"],
           "errand": ["f", "own"], "lay": ["c", 1.0]}
TWO = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b, "mul": lambda a, b: a * b, "min": min, "max": max,
       "gt": lambda a, b: 1.0 if a > b else 0.0}
NUMBERS = (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0, 2.0)
LIMITS = {"share": 1.0, "shown": 1.0, "trust": 1.0, "ask": 100.0, "again": 10.0, "want": 100.0, "errand": 10.0,
          "lay": 1.0}
SIZE = 15  # parts of one formula at most
SURPRISE = 0.6  # a forecast at least this sure that fails is a surprise
SETS = Path(__file__).with_name("piecesets")


def size(piece: list) -> int:
    return 1 if piece[0] in "cf" else 1 + sum(size(part) for part in piece[1:])


def faults(pieces: dict) -> list[str]:
    """What is wrong with a set of pieces that came from outside this file."""
    out = []

    def walk(place, piece):
        if not isinstance(piece, list) or not piece:
            out.append(f"{place}: {piece!r}")
        elif piece[0] == "f" and len(piece) == 2 and piece[1] in SIGNS[place]:
            pass
        elif piece[0] == "c" and len(piece) == 2 and isinstance(piece[1], int | float) and math.isfinite(piece[1]):
            pass
        elif (piece[0] in TWO and len(piece) == 3) or (piece[0] == "if" and len(piece) == 4):
            for part in piece[1:]:
                walk(place, part)
        else:
            out.append(f"{place}: {piece!r}")

    for place, piece in pieces.items():
        if place not in SIGNS:
            out.append(f"no such place: {place}")
            continue
        before = len(out)
        walk(place, piece)
        if len(out) == before and size(piece) > SIZE:
            out.append(f"{place}: too long")
    return out


def compiled(piece: list):
    """The formula as nested functions of the signs: it is asked thousands of times a life."""
    if piece[0] == "c":
        number = float(piece[1])
        return lambda signs: number
    if piece[0] == "f":
        name = piece[1]
        return lambda signs: signs[name]
    parts = [compiled(part) for part in piece[1:]]
    if piece[0] == "if":
        ask, yes, no = parts
        return lambda signs: yes(signs) if ask(signs) > 0.5 else no(signs)
    act, (a, b) = TWO[piece[0]], parts
    return lambda signs: act(a(signs), b(signs))


class Thought(Reasoning):
    """What the theorist thinks with, asking its pieces where they were rewritten."""

    def __init__(self, scale=None):
        super().__init__(scale)
        self.pieces: dict = {}  # place -> compiled formula, only where it differs from `PRESENT`
        self.agent = None

    def __getstate__(self):  # formulas are put in again by `Rewriting.rewrite`: functions cannot be kept in a file
        return self.__dict__ | {"pieces": {}}

    def told_by(self, place: str, signs: dict) -> float:
        value = self.pieces[place](signs)
        return max(0.0, min(LIMITS[place], value)) if math.isfinite(value) else 0.0

    def read(self, verb: str, things: tuple) -> dict:
        if (verb, *things, "read") not in self._cache:
            self.read_all(verb, [things])
        return self._cache[verb, *things, "read"]

    def read_all(self, verb: str, asked: list) -> None:
        """The reader answers many questions together in little more time than one."""
        from .reader import Held, weights_of  # it needs numpy, which the machines that only keep lives do not have

        if self._read is None:
            self._read = Held(weights_of(required()), self.context())
        numbers, shares = self._read.shares(verb, [flat_of(things) for things in asked])
        for things, line in zip(asked, shares.tolist(), strict=True):
            out: dict = {}
            for number, share in zip(numbers, line, strict=False):
                effect = self._read.effects[number][1]
                after = things if effect is None else carried_out(things, effect)
                out[after] = out.get(after, 0.0) + share
            self._cache[verb, *things, "read"] = out

    def look_over(self, things, others=None) -> None:
        """All acts on these things (or of each with each of `others`) that were never tried are read in one go."""
        if not self.blend:
            return
        cache, things = self._cache, [thing for thing in dict.fromkeys(things) if thing is not None]
        others = things if others is None else [thing for thing in dict.fromkeys(others) if thing is not None]
        pairs = None
        for verb in VERBS:
            if verb not in self.seen:
                continue
            if verb in TWO_HANDED:
                if pairs is None:
                    pairs = list(dict.fromkeys(pair for a in things for b in others for pair in ((a, b), (b, a))))
                asked = pairs
            else:
                asked = [(thing,) for thing in things]
            known = self.seen[verb]
            asked = [one for one in asked if (verb, *one, "read") not in cache and flat_of(one) not in known]
            if len(asked) > 1:
                self.read_all(verb, asked)

    def staleness(self, verb, flat) -> float:
        """The share of its theories that hold that this was seen before the law changed."""
        view = self.view()
        if not any(verb in turned for *_, turned in view.voices):
            return 0.0
        if verb not in view._numbers:
            view._numbers[verb] = {case: n for n, (case, _) in enumerate(view.acts[verb].items)}
        number = view._numbers[verb].get(flat)
        return 0.0 if number is None else sum(
            say for say, _, _, turned in view.voices if verb in turned and turned[verb][0] > number) / view.whole

    def turned(self, verb) -> float:
        view = self.view()
        return sum(say for say, _, _, turned in view.voices if verb in turned) / view.whole

    def of_case(self, verb, flat) -> dict:
        """The signs of something remembered."""
        agent, now = self.agent, self.agent.now
        seen_at = agent.seen_at.get((verb, flat), 0)
        surprised = agent.surprised.get(verb)
        return {"stale": self.staleness(verb, flat), "age": min(3.0, (now - seen_at) / DAY),
                "since": float(surprised is not None and seen_at >= surprised), "turned": self.turned(verb),
                **agent.feels(verb)}

    def context(self) -> list:
        cases = super().context()
        if "shown" not in self.pieces:
            return cases
        out = []
        for number, (verb, flat, told) in enumerate(cases):
            signs = self.of_case(verb, flat) | {
                "newer": (number + 1) / len(cases), "quiet": float(quiet(told))}
            if self.told_by("shown", signs) > 0.5:
                out.append((verb, flat, told))
        # the reader needs every act and two cases of it: without them it is shown all
        enough = {verb for verb, *_ in cases} == {verb for verb, *_ in out}
        return out if enough else cases

    def other(self, verb, things, flat) -> float:
        """Do its theories now say something else of this act than what it remembers?"""
        told = self.view().outcomes(verb, flat)
        best = max(told, key=told.__getitem__)
        return float(best[: len(things)] != super(Reasoning, self)._predict(
            verb, things[0], things[1] if len(things) == 2 else None)[: len(things)])

    def _predict(self, verb, a, b):
        if not self.pieces or verb not in self.seen or verb not in VERBS:
            return super()._predict(verb, a, b)
        inputs = (a,) if b is None else (a, b)
        flat = flat_of(inputs)
        if flat in self.seen[verb]:
            if "trust" in self.pieces:
                signs = self.of_case(verb, flat) | {"other": self.other(verb, inputs, flat)}
                counts = self.told_by("trust", signs) > 0.5
            else:
                counts = not self.view().stale(verb, flat)
            if counts:
                return super(Reasoning, self)._predict(verb, a, b)
        told = self.view().outcomes(verb, flat)
        if self.blend:
            read, share = self.read(verb, inputs), 0.5
            if "share" in self.pieces:
                one, two = (max(said, key=said.__getitem__) for said in (told, read))
                share = self.told_by("share", {
                    "told": told[one], "read": read[two], "same": float(one == two), "turned": self.turned(verb),
                    "cases": min(1.0, len(self.seen[verb]) / 100), **self.agent.feels(verb)})
            told = {after: (1 - share) * told.get(after, 0.0) + share * read.get(after, 0.0)
                    for after in {**told, **read}}
        best = max(told, key=told.__getitem__)
        return best[0], best[1] if b is not None else None, "", told[best] * (1 - 0.3 * self.unlike(verb, inputs))


def a_half() -> float:
    return 0.5


class Rewriting:
    """Before a theorist: it thinks with `Thought` and asks its pieces what acts are worth."""

    def __init__(self, seed: int, parts=(), pieces=None, **kinds):
        self.rewrite(pieces or {})
        super().__init__(seed, parts, **kinds)

    def rewrite(self, pieces: dict) -> None:
        wrong = faults(pieces)
        if wrong:
            raise ValueError("; ".join(wrong))
        self.pieces = {place: compiled(piece) for place, piece in pieces.items() if piece != PRESENT[place]}
        model = getattr(self, "model", None)
        if model is not None:
            model.pieces = self.pieces
            model._read = None
            model._cache.clear()
            self._worth = {}

    def __getstate__(self):
        return self.__dict__ | {"pieces": {}}

    def _begin(self):
        self.shown_at: dict = {}  # (act, place, value) -> when it last saw what this act does to such a thing
        self.seen_at: dict = {}  # (act, inputs) -> when it last saw what comes of it
        self.surprised: dict = {}  # act -> when a sure forecast, or something remembered, last failed
        super()._begin()
        if isinstance(self.missed, defaultdict):  # the finder's, with a nameless function that no file can keep
            self.missed = defaultdict(a_half, self.missed)

    def fresh(self):
        plain = super().fresh()
        model = Thought(plain.scale)
        model.theories, model.eclipse, model.blend = plain.theories, plain.eclipse, plain.blend
        model.pieces, model.agent = self.pieces, self
        return model

    def feels(self, verb) -> dict:
        when = self.surprised.get(verb)
        return {"late": self.missed.get(verb, 0.0), "day": min(1.0, self.now / (7 * DAY)),
                "shock": 0.0 if when is None else max(0.0, 1 - (self.now - when) / DAY)}

    def due(self, verb, flat) -> dict:
        """Of the values that may decide what this act does: is there one it was not shown since the last surprise with
        this act, and how many days is the longest wait for one?"""
        places = [place for side in self.model.counting_places(verb, len(flat) // 3) for place in side]
        last = min((self.shown_at.get((verb, place, flat[place]), 0) for place in places), default=self.now)
        surprised = self.surprised.get(verb)
        return {"untested": float(surprised is not None and last < surprised),
                "waited": min(3.0, (self.now - last) / DAY)}

    def interest(self, thing, bag=()):
        own = super().interest(thing, bag)
        if "want" not in self.pieces or self.goals == "chance":
            return own
        alone = [(verb, self.due(verb, tuple(thing))) for verb in VERBS if verb not in TWO_HANDED]
        verb, due = max(alone, key=lambda one: (one[1]["untested"], one[1]["waited"]))
        return self.model.told_by("want", due | self.feels(verb) | {
            "own": own, "held": float(thing in bag), "hour": self.now % DAY / DAY})

    def note(self, verb, old, new):
        flat = flat_of(old)
        had = self.model.seen.get(verb, {}).get(flat)
        if had is not None:
            failed = merge(had, describe(old, new)) is None
        elif verb in self.model.seen:
            told = self.model.predict(verb, *old)
            failed = told[3] >= SURPRISE and told[: len(old)] != new
        else:
            failed = False
        if failed:
            self.surprised[verb] = self.now
        self.seen_at[verb, flat] = self.now
        self.shown_at.update({(verb, place, value): self.now for place, value in enumerate(flat)})
        super().note(verb, old, new)

    def chains(self, things, target, depth):
        """`Second.chains`, looking over each bench before its acts are thought through: faster, and the same."""
        stack, best = [(tuple(things), 1.0, None, 0)], {}
        while stack:
            bench, chance, first, done = stack.pop()
            if not self.rote:
                self.model.look_over(bench)
            for operation in operations(bench, self.acts):
                after = list(bench)
                verb, *slots = operation
                outcome = self.apply(verb, *(bench[slot] for slot in slots))
                for slot, thing in zip(slots, outcome, strict=False):
                    after[slot] = thing
                after = tuple(after)
                if after == bench:
                    continue
                likely, start = chance * outcome[3], first or operation
                if target in after:
                    yield likely * 0.85**done, start
                elif done + 1 < depth and likely > best.get(after, 0.05):
                    best[after] = likely
                    stack.append((after, likely, start, done + 1))

    def reckoned(self, things, target):
        for _ in self.chains(things, target, 3):
            pass  # the search of `hindsight.surest` meets the same benches and finds all of it thought through
        return super().reckoned(things, target)

    def gather(self, senses):
        if self.goals != "chance" and not self.rote:  # what `interest` will ask of every thing that lies about
            bag, lying = senses["bag"], [label[1] for label in self.map.values() if label[0] == "thing"]
            self.model.look_over([*bag, *lying], [*bag, *lying[:NEAR + 1]])
        return super().gather(senses)

    def worth(self, verb, inputs):
        own = super().worth(verb, inputs)
        if "ask" not in self.pieces or self.goals == "chance" or verb not in VERBS or verb not in self.model.seen:
            return own
        model, flat = self.model, flat_of(inputs)
        said = self.apply(verb, *inputs)
        told = model.view().outcomes(verb, flat)
        differ = False
        if model.blend:
            read = model.read(verb, inputs)
            differ = max(told, key=told.__getitem__) != max(read, key=read.__getitem__)
        return model.told_by("ask", {
            "own": own, "unsure": 1 - said[3], "unlike": model.unlike(verb, inputs), "differ": float(differ),
            "changes": float(said[: len(inputs)] != inputs), "turned": model.turned(verb),
            "unheard": model.unheard(verb, inputs), **self.due(verb, flat),
            "cases": min(1.0, len(model.seen[verb]) / 100), **self.feels(verb)})

    def about_now(self, bag) -> dict:
        """Signs of the moment for what is done at places: the best act at hand of those that theories speak of, how
        long nothing new has turned up, and the hour of the day."""
        rival = max((self.novelty(operation, bag) for operation in operations(bag, VERBS)), default=0.0)
        return {"rival": rival, "news": min(1.0, (self.now - self.news_at) / DAY), "hour": self.now % DAY / DAY}

    def lay(self, senses):
        if "lay" in self.pieces and self.goals != "chance":
            signs = self.about_now(senses["bag"]) | {
                "offers": min(1.0, len(self.spots) / 4), "day": min(1.0, self.now / (7 * DAY)),
                "laid": min(1.0, sum(map(len, self.laid.values())) / 40)}
            if self.model.told_by("lay", signs) <= 0.5:
                return None
        return super().lay(senses)

    def novelty(self, operation, bag):
        own = super().novelty(operation, bag)
        verb, *slots = operation
        if verb not in VERBS and "errand" in self.pieces and self.goals != "chance":
            return self.model.told_by("errand", self.about_now(bag) | {
                "own": own, "uncovered": self.model.uncovered(verb, bag[slots[0]]),
                "cases": min(1.0, len(self.model.seen.get(verb, ())) / 30), **self.feels(verb)})
        if "again" not in self.pieces or self.goals == "chance" or verb not in VERBS:
            return own
        inputs = tuple(bag[slot] for slot in slots)
        if not self.model.tried(verb, *inputs):
            return own
        model, flat = self.model, flat_of(inputs)
        return model.told_by("again", model.of_case(verb, flat) | {
            "own": own, "other": model.other(verb, inputs, flat), **self.due(verb, flat)})


def rewriting(family: type) -> type:
    """The class of a theorist that asks its pieces; made once, by name, so that a life can be kept in a file."""
    return OWN[family.__name__]


def _made() -> dict:
    from .theorist import Pathfinder, Theorist

    return {family.__name__: type(f"Own{family.__name__}", (Rewriting, family), {"__module__": __name__})
            for family in (Theorist, Pathfinder)}


OWN = _made()
OwnTheorist, OwnPathfinder = OWN["Theorist"], OWN["Pathfinder"]


def load(name: str) -> dict:
    """`<set>-<number>`: one set of pieces of a kept file."""
    kept, _, number = name.rpartition("-")
    if not kept.replace("-", "").isalnum():
        raise ValueError(f"no such pieces: {name}")
    return json.loads((SETS / f"{kept}.json").read_text(encoding="utf-8"))["pieces"][int(number)]


# -- how the program makes new ones -----------------------------------------------------------------------------------
def drawn(place: str, dice: random.Random, deep: int = 2) -> list:
    if deep == 0 or dice.random() < 0.25:
        return ["f", dice.choice(SIGNS[place])] if dice.random() < 0.7 else ["c", dice.choice(NUMBERS)]
    act = dice.choice((*TWO, "if"))
    return [act, *(drawn(place, dice, deep - 1) for _ in range(3 if act == "if" else 2))]


def paths(piece: list, before: tuple = ()):
    yield before
    if piece[0] not in "cf":
        for n, part in enumerate(piece[1:], 1):
            yield from paths(part, (*before, n))


def at(piece: list, path: tuple) -> list:
    for n in path:
        piece = piece[n]
    return piece


def put(piece: list, path: tuple, part: list) -> list:
    if not path:
        return part
    out = list(piece)
    out[path[0]] = put(out[path[0]], path[1:], part)
    return out


YES_NO = ("untested", "held", "same", "since", "other", "quiet", "differ", "changes")  # signs that are 0 or 1
DECIDES = ("shown", "trust", "lay")  # places that ask only whether the formula is above 0.5


def _looks(place: str) -> list[dict]:
    """Two hundred situations drawn once for all: formulas that say the same in all of them are the same piece."""
    dice = random.Random(f"looks {place}")
    return [{sign: float(dice.random() < 0.5) if sign in YES_NO else 0.0 if dice.random() < 0.3 else dice.random()
             * (3 if sign in ("own", "age", "rival", "waited") else 1) for sign in SIGNS[place]} for _ in range(200)]


LOOKS = {place: _looks(place) for place in SIGNS}


def says(place: str, piece: list) -> tuple:
    """What a formula comes to in those situations."""
    asked = compiled(piece)
    told = [max(0.0, min(LIMITS[place], asked(signs))) for signs in LOOKS[place]]
    return tuple(one > 0.5 for one in told) if place in DECIDES else tuple(round(one, 3) for one in told)


def likeness(pieces: dict) -> str:
    """One name for all sets that do the same: places that come to what is written now are left out."""
    told = {place: says(place, piece) for place, piece in sorted(pieces.items())}
    return repr({place: one for place, one in told.items() if one != says(place, PRESENT[place])})


NOTHING = likeness({})


def changed(pieces: dict, dice: random.Random, others=(), places=None) -> dict:
    """One place of a set rewritten: a part replaced by one drawn by chance or taken from another good set, or the
    piece kept only while something holds. `places`: place -> how often it is chosen beside the others."""
    places = places or dict.fromkeys(SIGNS, 1.0)
    whole = PRESENT | pieces
    for _ in range(100):
        place = dice.choices(tuple(places), tuple(places.values()))[0]
        piece, chance = whole[place], dice.random()
        if others and chance < 0.3:
            source = (PRESENT | dice.choice(others))[place]
            new = put(piece, dice.choice(list(paths(piece))), at(source, dice.choice(list(paths(source)))))
        elif chance < 0.6:  # the piece as it is, and something else when a condition holds
            new = ["if", ["gt", ["f", dice.choice(SIGNS[place])], drawn(place, dice, 0)], drawn(place, dice, 1), piece]
        elif chance < 0.8:
            new = [dice.choice(tuple(TWO)), piece, drawn(place, dice, 1)]
        else:
            new = put(piece, dice.choice(list(paths(piece))), drawn(place, dice))
        if new != piece and size(new) <= SIZE:
            made = {**whole, place: new}
            return {name: part for name, part in made.items() if part != PRESENT[name]}
    return dict(pieces)
