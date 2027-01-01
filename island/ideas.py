"""Ideas for the learners after the third, each a switch, so that they can live alone and in every company.

Nothing here is judged: it is the workshop in which the next learner is looked for (`trial.py`). `parts` names the
switches that are on; with none of them this is the third learner.

dream     At night it imagines worlds that fit parts of what it saw and lives small jobs in them. Acts on which these
          worlds differ are tried by day, and the worlds vote on what it has never seen.
book      A book of own questions: worth most are the acts on which most of its own plans rest. Every question has a
          forecast and a term; one that stays unanswered loses half its worth every day.
market    Four kinds of mind stake capital on their own forecasts; who was right rules.
habit     The weights of its curiosity are changed at night and tried in imagined worlds beside the old ones; only a
          winner is kept.
immune    A saboteur of its own plants false memories in a copy; so it learns how well it finds them, then looks
          through the real memory. When sure forecasts suddenly fail it asks: is my memory rotten, or is the world new?
hard      Childhood on islands that a second algorithm bred to be hard for it.
births    Beliefs have a table of mortality and acts a table of children, both from childhood. It tests beliefs that are
          likely to die and prefers acts whose results had many children, the more so when its line is dying out.
letter    Every night it writes the shortest letter from which a newborn copy would know what it knows. What the
          newborn would get wrong is worth trying.
lone      A belief that hangs on one single observation is loaded with a second one.
eclipse   A cause can stand in the shadow of another: when the surface explains what the fire did, the fire has said
          nothing about the colour. Only the cause that did it counts as asked; the shaded ones stay open, and are asked
          again with inputs on which the shadow does not fall.
hunger    Having no question left is a warning, not a rest: the longer nothing new was tried, the more any untried act
          is worth.
hindsight Its forecasts at the exam come from what its own memory says about each step it only guesses
          (`hindsight.py`); what it does is not changed.
inquest   Every failed forecast opens a case on the features it had to do with. The failure speaks louder than what went
          as expected, and the case is closed only by three right forecasts in a row about the same feature.
barren    A surface of which two tastes gave no strength is not tasted again: what is not food hurts a little
          each time, and every new surface made by its acts was tasted in every colour.
rested    Once spent it rests until it has recovered, instead of setting out again the moment it can stand: without
          this it walks a few steps, falls back under the line and turns home, for days on end.
unstuck   When a long stretch of walking, taking and laying has covered only a few cells, it drops what it meant to
          do, goes elsewhere and gathers for a while: two aims that undo each other's steps would hold it for days.
revise    When an act changes things in another way than it did before, on the features that count, the older record
          that says otherwise is dropped: the world may have changed, and many old cases would outvote the new one.
recheck   What it has not seen happen for a day is worth asking again: a law that was true may not be any more.
glance    The same, but only on the way: worth doing where it stands, never worth a walk of its own.
wary      `recheck` or `glance` only once the world has contradicted it: until then old answers are trusted.
stirred   For `recheck` or `glance`, an answer is old when the world has since shown something new: a value on a thing
          lying about that it never saw and never made (after the first day, and seen twice alike, so not noise).
out       Walled in by loose things: it lays one thing down, takes the one that bars the way and goes; with nowhere to
          lay it, it eats one thing to free a hand. It never lays down the thing that would close it in. Without this it
          would walk about inside for days.
letgo     What it put down to make room is not taken up again for a while: two things, each worth more than the other
          once the other is carried, held it on one spot for a hundred steps.
doubt     For `stirred`: an observation that contradicts an older one also makes every earlier answer old. One law has
          been seen to change, so what was learned before is worth asking again.
silence   For `revise`: that nothing happened is an outcome too. It drops the older changes it contradicts, and a change
          drops the older silences. Without it a law that stops acting is never unlearned.
aged      For `stirred`: an answer is also old after a day, whether or not the world has shown anything new. A law can
          change with nothing new in sight, and what is never tried again is never unlearned.
kin       For `recheck` with `revise`: a contradiction makes old every earlier answer about the same act, and only
          those. `doubt` asks everything again, which costs more than one changed law is worth.
twice     For `revise`: one contradiction is remembered, the second about the same features drops the older record. A
          single odd case must not cost what was learned from many.
young     Once an older answer was contradicted, what was seen since then counts three times when its laws are drawn
          from the memory: in a changed world many old cases would otherwise outvote a few new ones.
even      The weights of its laws are the mean over the second half of the passes through its memory, not those of
          the last pass: the last few cases shown would otherwise tip what it says about things never seen.
calm      Its laws are pulled three times harder towards knowing nothing: what only a few cases say stays quiet.
curio     When nothing new has turned up for a while, any act never tried becomes worth trying, however sure it is of
          the outcome: it goes back to the special places too. A belief never put to the test stays unfound.
bored     The same moment, but it then acts for a while as if every act were as good as any other.
sentry    An act not done for a day is worth doing again, the same things and all: the only way to notice that a law
          has changed. When one comes out otherwise, every act of that kind is due again.
chorus    Before saying how sure it is of a chain, it asks five worlds that each fit a random part of its memory
          whether every step would come out the same there; the fewer agree, the less sure it says it is.
tuner     A change of its own, tried and judged by itself: each night, for each act, it draws its laws in three ways
          (as ever, `even`, `calm`) from two thirds of its memory, sees which foretells the third it did not see, and
          draws them that way until the next night. A way takes over only if it foretells strictly more.
intuit    What an act never tried will do is told by the intuition network (`intuit.py`), which reads everything
          remembered, of all verbs together. Its weights are private; not one of `PARTS`.
"""

import json
import random
from collections import deque
from pathlib import Path

from . import world as w
from .agents import Explorer
from .bench import act as after_act
from .bench import operations
from .hindsight import NO_CHAIN, WEIGHTS, errors, forecast, holds, surest
from .intuit import prepared as intuition_context
from .intuit import required as intuition_weights
from .intuit import shares as intuition_shares
from .model import Model, describe
from .physics import VERBS, Thing
from .second import DECAY, EPOCHS, RATE, Logistic, carried_out, effects_of, merge, quiet
from .third import SCALE, Raised, Third, fit, keys_of, weighed
from .world import DIRS

PARTS = ("dream", "book", "market", "habit", "immune", "hard", "births", "letter", "lone", "eclipse", "hunger",
         "inquest", "hindsight", "rested", "unstuck", "revise", "recheck", "glance", "wary", "stirred", "out",
         "diary", "barren", "letgo", "doubt", "silence", "aged", "kin", "twice", "young",
         "even", "calm", "chorus", "curio", "bored", "sentry", "rare", "edge", "thorough",
         "tuner")
CALM, SPELL = 1200, 600  # curio, bored: steps without anything new that are enough; how long a bored spell lasts
RARE = 8  # rare, edge: a change seen fewer times than this is not yet well known
TABLES = Path(__file__).with_name("ideas.json")
OLD, AGAIN, GLANCE = 2400, 1.0, 0.5  # recheck, glance: steps until an answer is old; what asking again is then worth
PACING, FEW, ASIDE = 60, 8, 40  # unstuck: steps looked back on, cells that are too few, steps aside
SPENT, RECOVERED = 15, 50  # strength at which the rested agent turns home, and at which it sets out again
BARREN = 2  # barren: tastes of one surface that gave nothing before it stops tasting that surface
LETGO = 200  # letgo: steps for which a thing it put down to make room is not taken up again
ROOMY = 30  # fewer cells than this to walk in is being walled in, at home as much as anywhere
CLEAR = 6  # steps walked towards home after a way was opened, so that the gap is not filled again at once
WORLDS, FLOOR = 5, 0.03
HABIT = {"new": 2.0, "unsure": 0.5, "change": 0.3, "threshold": 0.45}


def tables() -> dict:
    return json.loads(TABLES.read_text(encoding="utf-8")) if TABLES.exists() else {}


CARRIED = tables()
HARD = {verb: {tuple(key): size for key, size in pairs} for verb, pairs in CARRIED.get("hard", {}).items()} or SCALE


def flat_of(things) -> tuple:
    return tuple(value for thing in things for value in thing)


def things_of(flat: tuple) -> tuple:
    return tuple(Thing(*flat[i:i + 3]) for i in range(0, len(flat), 3))


def mark(model: Raised, verb: str, things) -> tuple:
    """What this act asks: the literals that count at least half as much as the one that counts most."""
    keys = model.counting(verb, flat_of(things))
    most = max(size for _, size in keys)
    return verb, *sorted(key for key, size in keys if 2 * size >= most)


class Near(Model):
    """The most like case it has seen; of equals the latest."""

    def __init__(self, scale):
        super().__init__()
        self.weigher = Raised(scale)

    def _predict(self, verb, a, b):
        inputs = (a,) if b is None else (a, b)
        flat = flat_of(inputs)
        keys = self.weigher.counting(verb, flat)
        whole, best = sum(size for _, size in keys), (0.0, None)
        for seen, outcome in self.seen.get(verb, {}).items():
            like = sum(size for key, size in keys if all(seen[i] == flat[i] for i in key[:len(key) // 2]))
            if like >= best[0] and like > 0:
                best = (like, outcome)
        if best[1] is None:
            return a, b, "", 0.0
        after = carried_out(inputs, best[1])
        return after[0], after[1] if b is not None else None, "", 0.9 * best[0] / whole


def steady_fit(samples: list, scale: dict, even: bool, calm: bool) -> tuple[list, dict]:
    """`third.fit` with the mean of the later passes (`even`) or a harder pull towards zero (`calm`)."""
    effects, labels = effects_of(samples)
    rows = [(keys_of(flat, scale), label) for (flat, _), label in zip(samples, labels, strict=True)]
    classes, weights, rng = len(effects) + 1, {}, random.Random(0)
    total, counted, decay = {}, 0, DECAY * (3 if calm else 1)
    for epoch in range(EPOCHS):
        rate = RATE / (1 + 0.05 * epoch)
        rng.shuffle(rows)
        for keys, label in rows:
            share = weighed(weights, keys, classes)
            for key, size in keys:
                weight = weights.setdefault(key, [0.0] * classes)
                for c in range(classes):
                    weight[c] += rate * (size * ((c == label) - share[c]) - decay * weight[c])
        if even and epoch >= EPOCHS // 2:
            counted += 1
            for key, weight in weights.items():
                total[key] = [a + b for a, b in zip(total.get(key, [0.0] * classes), weight, strict=True)]
    if counted:
        weights = {key: [value / counted for value in weight] for key, weight in total.items()}
    return effects, weights


class Asking(Raised):
    """The model of the third learner; with `eclipse` it knows which of its questions were really answered."""

    eclipse = even = calm = intuit = False

    def __init__(self, scale=None):
        super().__init__(scale)
        self.loud: set = set()  # (verb, inputs) of forecasts that failed
        self.young: set = set()  # (verb, inputs) seen since an older answer was contradicted (`young`)
        self.manner: dict = {}  # verb -> (even, calm), chosen at night (`tuner`)
        self.order: dict = {}  # (verb, inputs) in the order last seen (`intuit`)
        self._held = None  # `intuit`: what the network was last given, until the memory changes

    def _fit(self, verb):
        items = list(self.seen[verb].items())
        heavy = 2 * [(flat, told) for flat, told in items if (verb, flat) in self.loud]
        heavy += 2 * [(flat, told) for flat, told in items if (verb, flat) in self.young]
        even, calm = self.manner.get(verb, (self.even, self.calm))
        if even or calm:
            return steady_fit(items + heavy, self.scale[verb], even, calm)
        return fit(items + heavy, self.scale[verb])

    def causes(self, verb: str, flat: tuple, label: int) -> set[int]:
        """The places of the inputs that carry the effect `label`: the strongest and any at least half as strong."""
        weights, scale, pull = self._trees[verb][1], self.scale[verb], [0.0] * len(flat)
        for key, size in keys_of(flat, scale):
            if key and key in weights:
                places = key[:len(key) // 2]
                for place in places:
                    pull[place] += size * weights[key][label] / len(places)
        most = max(pull)
        return {place for place, p in enumerate(pull) if p >= 0.5 * most} if most > 0 else set(range(len(flat)))

    def _answered(self, verb: str) -> set:
        """Literals that an act could speak about: no other cause stood before them."""
        if ("answered", verb) not in self._trees:
            if verb not in self._trees:
                self._trees[verb] = self._fit(verb)
            effects, answered = self._trees[verb][0], set()
            for flat, told in self.seen[verb].items():
                keys = [key for key, _ in self.counting(verb, flat)]
                if not quiet(told):
                    label = 1 + next(n for n, effect in enumerate(effects) if merge(effect, told) is not None)
                    causes = self.causes(verb, flat, label)
                    keys = [key for key in keys if causes.intersection(key[:len(key) // 2])]
                answered.update(keys)
            self._trees["answered", verb] = answered
        return self._trees["answered", verb]

    def uncovered(self, verb, *things):
        if not self.eclipse or verb not in self.seen:
            return super().uncovered(verb, *things)
        flat, answered = flat_of(things), self._answered(verb)
        keys = self.counting(verb, flat)
        share = weighed(self._trees[verb][1], keys_of(flat, self.scale[verb]), len(self._trees[verb][0]) + 1)
        label = max(range(len(share)), key=share.__getitem__)
        causes = self.causes(verb, flat, label) if label else set(range(len(flat)))
        open_ = sum(size for key, size in keys if key not in answered and causes.intersection(key[:len(key) // 2]))
        return min(1.0, open_ / max(size for _, size in keys))  # one open question is worth the walk

    def note(self, verb, before, after):
        flat = flat_of(before)
        had = self.seen.get(verb, {}).get(flat)
        surprise = super().note(verb, before, after)
        self._trees.pop(("answered", verb), None)
        if self.intuit:  # the network reads all verbs together: what one shows changes what it says of another
            self.order.pop((verb, flat), None)
            self.order[verb, flat] = None
            if had != self.seen[verb][flat]:
                self._held = None
                self._cache.clear()
        return surprise

    def recall(self, seen, met):
        self._held = None
        return super().recall(seen, met)

    def context(self) -> list:
        """Every distinct act remembered, of all verbs, the one seen last at the end."""
        known = [(verb, flat) for verb, flat in self.order if verb in VERBS and flat in self.seen.get(verb, {})]
        older = [(verb, flat) for verb, flats in self.seen.items() if verb in VERBS
                 for flat in flats if (verb, flat) not in self.order]
        return [(verb, flat, self.seen[verb][flat]) for verb, flat in older + known]

    def _predict(self, verb, a, b):
        inputs = (a,) if b is None else (a, b)
        flat = flat_of(inputs)
        if not self.intuit or verb not in self.seen or flat in self.seen[verb] or verb not in VERBS:
            return super()._predict(verb, a, b)
        if self._held is None:
            self._held = intuition_context(self.context())
        effects, share = intuition_shares(self._held, verb, flat)
        best = max(range(len(share)), key=share.__getitem__)
        after = inputs if best == 0 else carried_out(inputs, effects[best - 1])
        return after[0], after[1] if b is not None else None, "", share[best]


class Market(Asking):
    def __init__(self, scale=None):
        super().__init__(scale)
        self.minds = [Logistic(), Model(), Near(self.scale)]
        start = CARRIED.get("capital", {})
        self.capital = {verb: list(start.get(verb, [0.25] * 4)) for verb in VERBS}

    def _forecasts(self, verb, a, b):
        return [super()._predict(verb, a, b), *(mind.predict(verb, a, b) for mind in self.minds)]

    def _predict(self, verb, a, b):
        flat = flat_of((a,) if b is None else (a, b))
        if verb not in self.seen or flat in self.seen[verb]:
            return super()._predict(verb, a, b)
        votes: dict = {}
        for told, capital in zip(self._forecasts(verb, a, b), self.capital[verb], strict=True):
            votes[told[:2]] = votes.get(told[:2], 0.0) + capital * max(told[3], 0.01)
        best = max(votes, key=votes.__getitem__)
        return *best, "", votes[best]

    def note(self, verb, before, after):
        if verb in self.seen and flat_of(before) not in self.seen[verb]:
            told = self._forecasts(verb, before[0], before[1] if len(before) == 2 else None)
            stakes = [t[3] if t[:len(before)] == after else 0.1 * (1 - t[3]) for t in told]
            grown = [c * max(s, 0.02) ** 0.5 for c, s in zip(self.capital[verb], stakes, strict=True)]
            whole = sum(grown)
            self.capital[verb] = [FLOOR + (1 - 4 * FLOOR) * g / whole for g in grown]
        for mind in self.minds:
            mind.note(verb, before, after)
        return super().note(verb, before, after)

    def recall(self, seen, met):
        for mind in self.minds:
            mind.seen = {verb: dict(flats) for verb, flats in seen.items()}
            mind._trees.clear()
            mind._cache.clear()
        return super().recall(seen, met)


def bucket(sure: float, uncovered: float, same: bool) -> str:
    return f"{min(4, int(sure * 5))}{0 if uncovered == 0 else 1 if uncovered <= 0.5 else 2}{int(same)}"


def signature(before: tuple, after: tuple) -> str:
    """What kind of thing an act makes: which feature got which value, or 'used up'."""
    told = []
    for old, new in zip(before, after, strict=False):
        told.append("-" if new is None else "".join("." if x == y else str(y) for x, y in zip(old, new, strict=True)))
    return "/".join(told)


class Ideas(Third):
    waits = 400  # steps before it reaches again for what could not be taken (0: it stands there, as learners 1 to 3)

    def __init__(self, seed: int, parts=(), **kinds):
        self.parts = frozenset(parts)
        unknown = self.parts - set(PARTS) - {"intuit"}  # not in PARTS: the breeder has no weights to give it
        if "intuit" in self.parts:
            intuition_weights()
        if unknown:
            raise ValueError(f"no such idea: {sorted(unknown)}")
        self.scale = HARD if "hard" in self.parts else SCALE
        super().__init__(seed, **kinds)
        self.dreams = random.Random(f"dreams {seed}")
        self.habit, self.won = dict(HABIT), 0
        self.alarms: list = []
        self.unripe: dict = {}  # cell -> step before which taking is not tried again
        self.spent = False
        self.trail, self.aside = deque(maxlen=PACING), 0
        self.leaving_pocket = 0
        self._begin()

    # -- what is held, and what is lost with it ------------------------------------------------------------------
    def fresh(self) -> Raised:
        model = (Market if "market" in self.parts else Asking)(self.scale)
        model.eclipse = "eclipse" in self.parts
        model.even, model.calm = "even" in self.parts, "calm" in self.parts
        model.intuit = "intuit" in self.parts
        return model

    def _begin(self):
        self.model, self.other = self.fresh(), Model()
        self.known: dict[Thing, None] = {}  # things seen, oldest first
        self.worlds, self.doubt, self.wanted, self.waiting = [], {}, {}, {}
        self.newborn, self.letter_size, self.missed = None, 0, {verb: 0.5 for verb in VERBS}
        self.late, self.right, self.told, self.written = deque(maxlen=10), deque(maxlen=60), [], 0
        self.answered_at: dict = {}  # what an act asks -> the step at which it was last answered
        self.shaken = False  # whether an older answer was ever contradicted
        self.values, self.stirred_at = set(), 0  # (feature, value) it saw or made; when the world last showed a new one
        self.news_at, self.spell, self.tested = 0, 0, {}  # curio, bored, sentry
        self.family, self.kin = {}, deque(maxlen=20)
        self.often: dict = {}  # (verb, what changed) -> times it was seen (rare, edge)
        self.cases: dict = {}  # (verb, place, value) -> right forecasts since the last failure
        self.dropped: dict[Thing, int] = {}  # letgo: thing put down to make room -> when
        self.odd: set = set()  # twice: (verb, features) contradicted once
        self.slept, self.now, self.fed = 0, 0, 0
        self.missteps = None  # what the memory says about its own guesses; built when first asked
        self._settle()

    def _settle(self):
        """Counts and caches that follow from the memory."""
        self.support: dict = {}
        for verb, flats in self.model.seen.items():
            for flat in flats:
                asked = mark(self.model, verb, things_of(flat))
                self.support[asked] = self.support.get(asked, 0) + 1
        self._worth, self._voted, self.missteps, self.singers = {}, {}, None, None

    def _hold(self, seen, met):
        trust, loud = getattr(self.model, "capital", None), getattr(self.model, "loud", set())
        young, manner = getattr(self.model, "young", set()), getattr(self.model, "manner", {})
        order = getattr(self.model, "order", {})
        self.model = self.fresh().recall(seen, met)
        self.model.loud, self.model.young, self.model.manner, self.model.order = loud, young, manner, order
        if trust:  # which mind is right is not a memory of the island
            self.model.capital = trust
        self._settle()

    def restore(self, kept):
        trust, loud, young = getattr(self.model, "capital", None), self.model.loud, self.model.young
        order = self.model.order
        Explorer.restore(self, kept)
        self._hold(self.model.seen, self.model.met)
        self.model.loud, self.model.young, self.model.order = loud, young, order
        if trust:
            self.model.capital = trust

    def harm(self, rng):
        """The planted harm reaches every copy of the memory, not only the first."""
        super().harm(rng)
        self.other.seen = {verb: dict(flats) for verb, flats in self.model.seen.items()}
        self.other._trees.clear()
        self.other._cache.clear()
        self.worlds, self.newborn = [], None
        self._hold(self.model.seen, self.model.met)

    # -- the day --------------------------------------------------------------------------------------------------
    def act(self, senses):
        if senses["day"] != self.day and not self.memory:
            self.day, self.food = senses["day"], {}
            self._begin()
        self.now = senses["step"]
        if senses["event"] == "collapsed":
            self.last = None  # it woke elsewhere with other strength: that says nothing about its last act or its body
        if self.waits and self.last and self.last[0] == "take" and self.before["bag"] == senses["bag"]:
            dx, dy = DIRS[self.last[1]]
            self.unripe[senses["at"][0] + dx, senses["at"][1] + dy] = self.now + self.waits
        for cell, label in senses["seen"].items():
            if label[0] == "thing" and not self.noisy(cell):
                self.known[label[1]] = None
        self.known.update((thing, None) for thing in senses["bag"] if thing is not None)
        if senses["night"] and self.slept < senses["day"]:
            self.slept = senses["day"]
            self.sleep()
        if "book" in self.parts and self.goals != "chance" and senses["step"] >= self.written:
            self.written = senses["step"] + 400
            self.write()
        if not self.parts.isdisjoint({"curio", "bored"}) and self.now - max(self.news_at, self.spell) > CALM:
            self.spell = self.now + SPELL
            self.visited.clear()  # the special places are worth another call
        if "bored" in self.parts and self.now < self.spell and self.goals != "chance":
            own, self.goals = self.goals, "chance"
            try:
                return Explorer.act(self, senses)
            finally:
                self.goals = own
        return Explorer.act(self, senses)

    def look(self, senses):
        if not self.parts.isdisjoint({"curio", "bored"}):
            seen = [label[1] for cell, label in senses["seen"].items()
                    if label[0] == "thing" and self.map.get(cell) == label]
            new = {literal for thing in seen for literal in enumerate(thing)} - self.values
            if new:
                self.news_at = senses["step"]
                if "stirred" not in self.parts:
                    self.values |= new
        if "stirred" in self.parts:
            self.values.update(literal for thing in senses["bag"] if thing is not None for literal in enumerate(thing))
            for cell, label in senses["seen"].items():
                if label[0] == "thing" and self.map.get(cell) == label:  # alike as at the last look
                    new = set(enumerate(label[1])) - self.values
                    if new:
                        self.values |= new
                        if senses["day"] > 1:
                            self.stirred_at = senses["step"]
        super().look(senses)

    def outdated(self, asked) -> bool:
        when = self.answered_at.get(asked)
        if when is None:
            return False
        if when < 0:  # kin
            return True
        if "stirred" not in self.parts:
            return self.now - when > OLD
        return when < self.stirred_at or ("aged" in self.parts and self.now - when > OLD)

    def open_cells(self, at, shut=()) -> tuple[list, list]:
        """Every cell that can be walked to from `at`, and the loose things that stand at its edge."""
        barred = {c for c, label in self.map.items() if label[0] not in ("shelter", "soil", "cave")}
        barred |= {c for c, since in self.walls.items() if self.moves - since < 400}
        barred |= set(shut)
        barred.add(at)  # from here on: not to be walked to, or walked to already
        pocket, doors = [at], []
        known, steps, last = self.map.get, tuple(DIRS.values()), w.SIZE - 1
        for x, y in pocket:  # grows while it is walked
            for dx, dy in steps:
                cell = (x + dx, y + dy)
                label = known(cell)
                if label and label[0] == "thing" and not self.noisy(cell):
                    doors.append(((x, y), cell))
                elif cell not in barred and 0 < x + dx < last and 0 < y + dy < last:
                    barred.add(cell)
                    pocket.append(cell)
        return pocket, doors

    def walled(self, at) -> bool:
        if len(self.open_cells(at)[0]) < ROOMY:
            return True
        return at != w.SHELTER and self.path(at, w.SHELTER) is None

    def keeping_a_way(self, senses, action):
        """Never lay down the thing that would wall it in: another side, or walk on and lay it elsewhere."""
        if action[0] != "put":
            return action
        x, y = at = senses["at"]
        beside = {name: (x + dx, y + dy) for name, (dx, dy) in DIRS.items()}
        now = self.open_cells(at)[0]

        def shuts(name) -> bool:
            then = self.open_cells(at, (beside[name],))[0]
            return len(then) < ROOMY or (w.SHELTER in now and w.SHELTER not in then)

        if not shuts(action[2]):
            return action
        for name, cell in beside.items():
            if name != action[2] and cell in now and cell not in self.map and not shuts(name):
                return "put", action[1], name
        return self.wander()

    def way_out(self, senses):
        """The next act of getting out from among loose things, or None when it is not walled in."""
        at, bag = senses["at"], senses["bag"]
        if not self.walled(at):
            return None
        doors = self.open_cells(at)[1]
        if not doors:
            return None

        def opens(door) -> bool:
            label, since = self.map.pop(door), self.walls.pop(door, None)
            found = not self.walled(at)
            self.map[door] = label
            if since is not None:
                self.walls[door] = since
            return found

        def far(pair) -> int:
            return abs(pair[1][0] - w.SHELTER[0]) + abs(pair[1][1] - w.SHELTER[1])

        stand, door = next((pair for pair in doors if opens(pair[1])), None) or min(doors, key=far)
        if at != stand:
            return self.towards(senses, stand)
        if None in bag:
            self.walls.pop(door, None)
            self.leaving_pocket = CLEAR
            return "take", self.side(senses, door)
        inside = self.open_cells(at)[0]
        free = [n for n, (dx, dy) in DIRS.items() if (at[0] + dx, at[1] + dy) in inside]
        if not free:  # no room to lay anything down: a hand is freed by eating what it holds, food or not
            harm = [self.food.get((t.colour, t.surface), (None, 0))[1] for t in bag]
            return "eat", min(range(len(bag)), key=lambda i: (harm[i] > 0, self.interest(bag[i], bag)))
        return "put", min(range(len(bag)), key=lambda i: self.interest(bag[i], bag)), free[0]

    def worth_tasting(self, thing) -> bool:
        if not super().worth_tasting(thing):
            return False
        if "barren" not in self.parts:
            return True
        gains = [gain for (_, surface), (gain, _) in self.food.items() if surface == thing.surface]
        return len(gains) < BARREN or any(gain > 0 for gain in gains)

    def choose(self, senses):
        if "out" not in self.parts:
            return self.busy(senses)
        if senses["strength"] >= SPENT:
            step = self.way_out(senses)
            if not step and self.leaving_pocket:
                self.leaving_pocket -= 1
                step = self.towards(senses, w.SHELTER)
            if step:
                self.aim = None
                return step
        return self.keeping_a_way(senses, self.busy(senses))

    def busy(self, senses):
        """What it does when nothing is in its way."""
        if "unstuck" in self.parts and self.pacing(senses):
            return self.wander() if self.aside > ASIDE // 2 else self.gather(senses)
        chosen = self.cared(senses)
        if "unstuck" in self.parts:
            if chosen[0] in ("move", "take", "put"):  # picking up and laying down on one spot is pacing too
                self.trail.append(senses["at"])
            else:
                self.trail.clear()
        return chosen

    def pacing(self, senses) -> bool:
        if not self.aside and len(self.trail) == PACING and len(set(self.trail)) <= FEW:
            self.aside, self.aim = ASIDE, None
            self.trail.clear()
        if not self.aside:
            return False
        self.aside -= 1
        return senses["strength"] >= SPENT

    def cared(self, senses):
        if "rested" not in self.parts:
            return super().choose(senses)
        strength = senses["strength"]
        self.spent = strength < SPENT or (self.spent and strength < RECOVERED)
        if not self.spent:
            return super().choose(senses)
        for slot, thing in enumerate(senses["bag"]):  # food it knows, or one it has never tried, comes before rest
            if thing is not None and (self.good_food(thing) or (thing.colour, thing.surface) not in self.food):
                return "eat", slot
        return self.towards(senses, w.SHELTER) or ("rest",)

    def gather(self, senses):
        unripe = {cell: label for cell, label in self.map.items()
                  if label[0] == "crop" and self.now < self.unripe.get(cell, 0)}
        for cell in unripe:
            del self.map[cell]
        chosen = super().gather(senses)
        self.map.update(unripe)
        if "letgo" in self.parts and chosen and chosen[0] == "put":
            self.dropped[senses["bag"][chosen[1]]] = self.now
        return chosen

    def wanted_again(self, thing) -> bool:
        return "letgo" not in self.parts or self.now - self.dropped.get(thing, -LETGO) >= LETGO

    def note(self, verb, old, new):
        if self.model.tried(verb, *old):
            first = False
        else:
            first = True
            told = self.model.predict(verb, *old)
            sure, right = told[3], told[:len(old)] == new
            self.missed[verb] = 0.85 * self.missed[verb] + 0.15 * (1 - (sure if right else 0.0))
            if sure >= 0.6:
                self.late.append((verb, old, right))
                self.right.append(right)
            if "inquest" in self.parts:
                self.inquire(verb, flat_of(old), right)
        had = self.model.seen.get(verb, {}).get(flat_of(old))
        self.tested[verb, *old] = self.now
        if had is not None and merge(had, describe(old, new)) is None:  # the very same act came out otherwise
            if "sentry" in self.parts:
                self.tested.update({key: -OLD - 1 for key in self.tested if key[0] == verb and key != (verb, *old)})
            if "doubt" in self.parts:
                self.stirred_at = self.now
            if "kin" in self.parts:
                self.age(verb)
            if "young" in self.parts:
                self.shaken = True
        if "revise" in self.parts:
            self.refuted(verb, old, new)
        if "young" in self.parts and self.shaken:
            self.model.young.add((verb, flat_of(old)))
        if new != old:
            change = verb, signature(old, new)
            self.often[change] = self.often.get(change, 0) + 1
        asked = mark(self.model, verb, old)
        self.answered_at[asked] = self.now
        made = {literal for thing in new if thing is not None for literal in enumerate(thing)}
        if made - self.values:
            self.news_at = self.now
        self.values |= made
        self.told.append((verb, old, new))
        self.missteps = self.singers = None
        super().note(verb, old, new)
        if first:
            self.fed = self.now
            self.support[asked] = self.support.get(asked, 0) + 1
            if new != old:
                self.kin.append(any(thing in self.family for thing in old))
                self.family.update((thing, None) for thing in new if thing is not None and thing not in old)
        for book in (self.doubt, self.wanted, self.waiting):
            book.pop(asked, None)
        self._worth, self._voted = {}, {}
        if "immune" in self.parts:
            self.feel()

    def refuted(self, verb, old, new):
        """Drop the older changes that the newest one contradicts on the features that count."""
        flat, now = flat_of(old), describe(old, new)
        silent, heard = quiet(now), "silence" in self.parts
        if silent and not heard:
            return
        literals = mark(self.model, verb, old)[1:]

        def contradicts(told) -> bool:
            if quiet(told) != silent:  # one says that nothing happens, the other that something does
                return heard
            return not silent and merge(told, now) is None

        gone = [seen for seen, told in self.model.seen.get(verb, {}).items()
                if seen != flat and contradicts(told) and all(holds(seen, key) for key in literals)]
        if not gone:
            return
        if "twice" in self.parts and (verb, literals) not in self.odd:
            self.odd.add((verb, literals))
            return
        self.shaken = True
        if "kin" in self.parts:
            self.age(verb)
        if "doubt" in self.parts:
            self.stirred_at = self.now
        for memory in (self.model, self.other):
            for seen in gone:
                memory.seen.get(verb, {}).pop(seen, None)
            if not memory.seen.get(verb, True):  # nothing left of this act: as if never tried
                del memory.seen[verb]
        self.other._trees.clear()
        self.other._cache.clear()
        self._hold(self.model.seen, self.model.met)

    def age(self, verb):
        """Every answer about this act is old (`kin`)."""
        self.answered_at.update({asked: -1 for asked in self.answered_at if asked[0] == verb})

    def inquire(self, verb, flat, right):
        if not right:
            self.model.loud.add((verb, flat))
        for place, value in enumerate(flat):
            if not self.scale[verb].get((place,), 0.0):
                continue
            case = (verb, place, value)
            if not right:
                self.cases[case] = 0
            elif case in self.cases:
                self.cases[case] += 1
                if self.cases[case] >= 3:
                    del self.cases[case]

    def suspected(self, verb, flat) -> float:
        """Share of what counts here that stands in an open case."""
        scale = self.scale[verb]
        whole = sum(scale.get((place,), 0.0) for place in range(len(flat)))
        return sum(scale.get((place,), 0.0) for place, value in enumerate(flat)
                   if (verb, place, value) in self.cases) / whole if whole else 0.0

    def apply(self, verb, a, b=None):
        own = super().apply(verb, a, b)
        if not self.worlds or self.rote or self.model.tried(verb, *((a,) if b is None else (a, b))):
            return own
        key = (verb, a, b)
        if key not in self._voted:
            votes = {own[:2]: own[3]}
            for world in self.worlds:
                told = world.predict(verb, a, b)
                votes[told[:2]] = votes.get(told[:2], 0.0) + told[3] / len(self.worlds)
            best = max(votes, key=votes.__getitem__)
            self._voted[key] = (*best, "", votes[best] / 2)
        return self._voted[key]

    def agreed(self, chain) -> float:
        """Share of five worlds, each fitting a part of its memory, in which every step of the chain comes out alike."""
        if self.singers is None:  # their own dice: an exam never changes how the life goes on
            dice = random.Random(f"chorus {len(self.told)}")
            self.singers = [self.imagined(0.7, dice) for _ in range(WORLDS)]
        alike = sum(all(world.predict(verb, *inputs)[: len(inputs)] == outcome[: len(inputs)]
                        for verb, inputs, outcome in chain) for world in self.singers)
        return alike / WORLDS

    def forecast(self, things, target):
        own = self.reckoned(things, target)
        if "chorus" not in self.parts:
            return own
        chain = surest(self, things, target)
        return NO_CHAIN if chain is None else own * (0.5 + 0.5 * self.agreed(chain))

    def reckoned(self, things, target):
        if "hindsight" not in self.parts or WEIGHTS is None:
            return super().forecast(things, target)
        if self.missteps is None:
            self.missteps = errors(self.model)
        return forecast(self, WEIGHTS, self.missteps, things, target)

    # -- what an act is worth -------------------------------------------------------------------------------------
    def novelty(self, operation, bag):
        verb, *slots = operation
        if self.goals == "chance":
            return super().novelty(operation, bag)
        inputs = tuple(bag[s] for s in slots)
        key = (verb, *inputs)
        if key not in self._worth:
            self._worth[key] = 0.0 if self.model.tried(verb, *inputs) else self.worth(verb, inputs)
        worth = self._worth[key]
        again = AGAIN if "recheck" in self.parts else GLANCE if "glance" in self.parts else 0.0
        if again and (self.shaken or "wary" not in self.parts) and not self.model.tried(verb, *inputs):
            if self.outdated(mark(self.model, verb, inputs)):
                worth += again
        if "hunger" in self.parts:
            worth *= 2 ** min(4.0, (self.now - self.fed) / 200)
        if "curio" in self.parts and self.now < self.spell and not self.model.tried(verb, *inputs):
            worth += 1.0
        if "thorough" in self.parts and not self.model.tried(verb, *inputs):
            worth = max(worth, 0.46)  # never tried: done when nothing teaches more, whatever it is expected to do
        if "sentry" in self.parts and self.model.tried(verb, *inputs) and self.now - self.tested.get(key, 0) > OLD:
            worth = max(worth, 0.46)  # just above what is worth an act: done when nothing teaches more
        return worth

    def worth(self, verb, inputs) -> float:
        told = self.apply(verb, *inputs)
        outcome, sure, changes = told[:len(inputs)], told[3], told[:len(inputs)] != inputs
        uncovered, parts = self.model.uncovered(verb, *inputs), self.parts
        same = told[:2] == self.other.predict(verb, *inputs)[:2]
        if "births" in parts:
            dies = CARRIED["dies"].get(bucket(sure, uncovered, same), 0.5)
            children = CARRIED["children"].get(verb, {}).get(signature(inputs, outcome), 0.0) if changes else 0.0
            living = sum(self.kin) / len(self.kin) if self.kin else 1.0
            worth = 2.2 * dies + children * (1.2 if living < 0.5 else 0.5)
        else:
            habit = self.habit
            worth = habit["new"] * uncovered + habit["unsure"] * (1 - sure) + habit["change"] * changes
            if "letter" not in parts or self.newborn is None:
                worth += 0.6 * (not same)
        if "letter" in parts and self.newborn is not None:
            reader = self.newborn.predict(verb, *inputs)
            worth += 0.6 * (reader[:2] != told[:2]) + 0.4 * (1 - reader[3])
        asked = mark(self.model, verb, inputs)
        if "lone" in parts and uncovered == 0 and self.support.get(asked, 0) == 1:
            worth += 0.5
        if "rare" in parts and changes:  # an experiment on a change it has hardly seen
            worth += self.scarce(verb, inputs, outcome)
        if "edge" in parts and not changes:  # one feature away from such a change: does its condition hold here too?
            worth += 0.5 * self.near_rare(verb, flat_of(inputs))
        if "inquest" in parts:
            worth += 0.6 * self.suspected(verb, flat_of(inputs))
        if "dream" in parts:
            worth += 0.6 * self.doubt.get(asked, 0.0)
        if "book" in parts and self.wanted:
            worth *= (0.6 + 1.2 * self.wanted.get(asked, 0.0)) * (0.8 + 0.4 * self.missed[verb])
        return worth * HABIT["threshold"] / self.habit["threshold"]

    def scarce(self, verb, inputs, outcome) -> float:
        """How little a change is known: 1 for one never seen, 0 from `RARE` sightings on."""
        return max(0.0, 1 - self.often.get((verb, signature(inputs, outcome)), 0) / RARE)

    def near_rare(self, verb, flat) -> float:
        best = 0.0
        for seen, told in self.model.seen.get(verb, {}).items():
            if len(seen) == len(flat) and sum(x != y for x, y in zip(seen, flat, strict=True)) == 1 and not quiet(told):
                before = things_of(seen)
                best = max(best, self.scarce(verb, before, carried_out(before, told)))
        return best

    def interest(self, thing, bag=()):
        score = super().interest(thing, bag)
        if "inquest" in self.parts and self.goals != "chance":
            score += max(size > 0 and (verb, place + at, value) in self.cases
                         for verb in VERBS for at in ((0, 3) if verb in ("strike", "combine") else (0,))
                         for place, value in enumerate(thing) for size in (self.scale[verb].get((place + at,), 0.0),))
        if "book" in self.parts and self.goals != "chance" and self.wanted:
            asked = [mark(self.model, verb, (thing,)) for verb in ("heat", "wet")]
            others = [t for t in bag if t is not None and t != thing]
            asked += [mark(self.model, verb, pair) for verb in ("strike", "combine") for t in others
                      for pair in ((thing, t), (t, thing))]
            score += max(self.wanted.get(a, 0.0) for a in asked)
        return score

    # -- imagination ----------------------------------------------------------------------------------------------
    def imagined(self, share: float = 0.7, dice: random.Random | None = None) -> Raised:
        """A world that fits a random part of what it saw."""
        dice = dice or self.dreams
        seen = {verb: {flat: told for flat, told in flats.items() if dice.random() < share}
                for verb, flats in self.model.seen.items()}
        return Raised(self.scale).recall({verb: flats for verb, flats in seen.items() if flats}, {})

    def jobs(self, count: int):
        """(verb, inputs, forecast) of untried acts met in `count` small jobs of up to three acts with known things."""
        pool = list(self.known)
        if len(pool) < 5:
            return
        for _ in range(count):
            bench = self.dreams.sample(pool, 5)
            for _ in range(3):
                options = list(operations(bench))
                if not options:
                    break
                for operation in self.dreams.sample(options, min(6, len(options))):  # rather one that does something
                    verb, *slots = operation
                    inputs = tuple(bench[s] for s in slots)
                    told = self.model.predict(verb, *inputs)
                    if told[:len(inputs)] != inputs:
                        break
                if not self.model.tried(verb, *inputs):
                    yield verb, inputs, told
                bench = after_act(bench, operation, lambda *_, t=told: t)

    def sleep(self):
        if self.goals == "chance" and self.parts.isdisjoint({"dream", "immune", "tuner"}):
            return
        if "immune" in self.parts:
            self.audit()
        if "tuner" in self.parts:
            self.tune()
        if "dream" in self.parts:
            self.worlds = [self.imagined() for _ in range(WORLDS)]
            felt: dict = {}
            for verb, inputs, told in self.jobs(80):
                differ = sum(world.predict(verb, *inputs)[:2] != told[:2] for world in self.worlds) / WORLDS
                felt.setdefault(mark(self.model, verb, inputs), []).append(differ)
            self.doubt = {asked: sum(d) / len(d) for asked, d in felt.items()}
        if "letter" in self.parts:
            self.write_letter()
        if "habit" in self.parts and self.goals != "chance":
            self.rehearse()
        self._worth, self._voted = {}, {}

    def foretold(self, verb: str, items: list, way: tuple) -> int:
        """How many observations the laws drawn this way from the other two thirds of the memory foretell."""
        even, calm = way
        right = 0
        for fold in range(3):
            effects, weights = steady_fit([item for n, item in enumerate(items) if n % 3 != fold],
                                          self.scale[verb], even, calm)
            for flat, told in items[fold::3]:
                things = things_of(flat)
                share = weighed(weights, keys_of(flat, self.scale[verb]), len(effects) + 1)
                best = max(range(len(share)), key=share.__getitem__)
                after = things if best == 0 else carried_out(things, effects[best - 1])
                right += tuple(after) == tuple(things if quiet(told) else carried_out(things, told))
        return right

    def tune(self):
        """It tries its own ways of drawing laws on its own memory and keeps, for each act, the one that does best."""
        for verb, flats in self.model.seen.items():
            items = list(flats.items())
            if len(items) < 12:
                continue
            ways = [(False, False), (True, False), (False, True)]
            way = max(ways, key=lambda w: self.foretold(verb, items, w))  # of equals the first: as ever
            if way != self.model.manner.get(verb, (False, False)):
                self.model.manner[verb] = way
                self.model._trees.pop(verb, None)
                self.model._trees.pop(("answered", verb), None)
                self.model._cache.clear()
                self.missteps = self.singers = None

    def write(self):
        """The book: which untried acts do most of its own plans rest on?"""
        wanted: dict = {}
        for verb, inputs, told in self.jobs(60):
            asked = mark(self.model, verb, inputs)
            wanted[asked] = wanted.get(asked, 0.0) + (1 - told[3]) * (1.0 if told[:len(inputs)] != inputs else 0.3)
        for asked in wanted:
            self.waiting[asked] = self.waiting.get(asked, 0) + 1
            wanted[asked] *= 0.5 ** (self.waiting[asked] // 6)  # six rewritings are a day
        most = max(wanted.values(), default=0.0)
        self.wanted = {asked: worth / most for asked, worth in wanted.items()} if most else {}
        self._worth = {}

    def write_letter(self):
        letter: dict = {}
        for verb, flats in self.model.seen.items():
            chosen: dict = {}
            for _ in range(15):
                reader = Raised(self.scale).recall({verb: chosen} if chosen else {}, {})
                wrong: dict = {}
                for flat, told in flats.items():
                    if flat not in chosen:
                        things = things_of(flat)
                        guess = reader.predict(verb, *things)
                        if guess[:len(things)] != carried_out(things, told) or guess[3] < 0.3:
                            wrong.setdefault(mark(self.model, verb, things), flat)
                if not wrong:
                    break
                for flat in list(wrong.values())[:3]:
                    chosen[flat] = flats[flat]
            letter[verb] = chosen
        self.letter_size = sum(len(chosen) for chosen in letter.values())
        self.newborn = Raised(self.scale).recall({verb: chosen for verb, chosen in letter.items() if chosen}, {})

    # -- habits -----------------------------------------------------------------------------------------------------
    def practice(self, habit: dict, truth: Raised, seed: str) -> float:
        """How much of the imagined world `truth` a newborn with this habit knows after 40 acts."""
        rng, pool, mind = random.Random(seed), list(self.known), Raised(self.scale)
        bag = [rng.choice(pool) for _ in range(4)]
        for _ in range(40):
            best = (habit["threshold"], None)
            for verb, *slots in operations(bag):
                inputs = tuple(bag[s] for s in slots)
                if mind.tried(verb, *inputs):
                    continue
                told = mind.predict(verb, *inputs)
                worth = (habit["new"] * mind.uncovered(verb, *inputs) + habit["unsure"] * (1 - told[3])
                         + habit["change"] * (told[:len(inputs)] != inputs) + 0.001 * rng.random())
                if worth > best[0]:
                    best = (worth, (verb, slots, inputs))
            if best[1] is None:
                bag[rng.randrange(4)] = rng.choice(pool)
                continue
            verb, slots, inputs = best[1]
            after = truth.predict(verb, *inputs)[:len(inputs)]
            mind.note(verb, inputs, after)
            for slot, thing in zip(slots, after, strict=True):
                bag[slot] = rng.choice(pool) if thing is None else thing
        test, known = random.Random(seed + " test"), 0.0
        for number in range(120):
            verb = VERBS[number % 4]
            inputs = tuple(test.choice(pool) for _ in range(2 if verb in ("strike", "combine") else 1))
            due = truth.predict(verb, *inputs)
            known += (1.0 if due[:len(inputs)] != inputs else 0.3) * (mind.predict(verb, *inputs)[:2] == due[:2])
        return known

    def rehearse(self):
        if len(self.known) < 8 or not self.model.seen:
            return
        worlds = [self.imagined(0.85) for _ in range(3)]
        seeds = [f"{self.dreams.random()}" for _ in worlds]
        now = [self.practice(self.habit, world, seed) for world, seed in zip(worlds, seeds, strict=True)]
        for _ in range(2):
            tried = dict(self.habit)
            name = self.dreams.choice(sorted(tried))
            tried[name] *= 2 ** self.dreams.gauss(0, 0.8)
            then = [self.practice(tried, world, seed) for world, seed in zip(worlds, seeds, strict=True)]
            if sum(then) > sum(now) * 1.02 and sum(a > b for a, b in zip(then, now, strict=True)) >= 2:
                self.habit, now, self.won = tried, then, self.won + 1

    # -- the immune system ------------------------------------------------------------------------------------------
    def suspicion(self, verb: str, items: list) -> list[float]:
        """For every observation: how surely the rest of the memory says something else."""
        doubt = [0.0] * len(items)
        for fold in range(3):
            rest = {flat: told for n, (flat, told) in enumerate(items) if n % 3 != fold}
            judge = Raised(self.scale).recall({verb: rest}, {})
            for n in range(fold, len(items), 3):
                flat, told = items[n]
                things = things_of(flat)
                guess = judge.predict(verb, *things)
                if guess[:len(things)] != carried_out(things, told):
                    doubt[n] = guess[3]
        return doubt

    def audit(self):
        """Plant false memories in a copy to learn at which doubt it finds them, then look through the real memory."""
        for verb, flats in list(self.model.seen.items()):
            items = list(flats.items())
            if len(items) < 12:
                continue
            _, labels = effects_of(items)
            planted = list(items)
            chosen = self.dreams.sample(range(len(items)), max(2, len(items) // 15))
            false = set()
            for n in chosen:
                others = [m for m in range(len(items)) if labels[m] != labels[n]]
                if others:
                    planted[n] = (items[n][0], items[self.dreams.choice(others)][1])
                    false.add(n)
            if not false:
                continue
            doubt, best = self.suspicion(verb, planted), (0.0, None)
            for bar in (0.4, 0.55, 0.7, 0.85):
                found = sum(doubt[n] >= bar for n in false) / len(false)
                wrong = sum(d >= bar for n, d in enumerate(doubt) if n not in false) / max(1, len(items) - len(false))
                if found - 3 * wrong > best[0]:
                    best = (found - 3 * wrong, bar)
            if best[1] is None:
                continue
            asked = [mark(self.model, verb, things_of(flat)) for flat, _ in items]
            for n, value in enumerate(self.suspicion(verb, items)):
                peers = [labels[m] for m in range(len(items)) if m != n and asked[m] == asked[n]]
                if value >= best[1] and len(peers) >= 2 and len(set(peers)) == 1 and peers[0] != labels[n]:
                    del flats[items[n][0]]
                    self.alarms.append("one false memory")
        self._hold(self.model.seen, self.model.met)

    def feel(self):
        """Confident forecasts that suddenly fail: a rotten memory contradicts itself, a changed world does not."""
        if len(self.late) < 8 or sum(right for *_, right in self.late) > 0.4 * len(self.late):
            return
        if len(self.right) < 20 or sum(self.right) < 0.6 * len(self.right):
            return
        doubts = [value >= 0.4 for verb, flats in self.model.seen.items() if len(flats) >= 9
                  for value in self.suspicion(verb, list(flats.items()))]
        recent = self.told[-len(self.late):]
        if doubts and sum(doubts) > 0.35 * len(doubts):
            self.alarms.append("memory rotten")
            seen: dict = {}
            for verb, old, new in recent:
                seen.setdefault(verb, {})[flat_of(old)] = describe(old, new)
            self._hold(seen, {})
        else:
            self.alarms.append("world changed")
            for verb, old, right in self.late:
                if right:
                    continue
                keys = self.model.counting(verb, flat_of(old))
                key = max(keys, key=lambda k: k[1])[0]
                places = key[:len(key) // 2]
                fresh = {flat_of(o) for v, o, _ in recent if v == verb}
                flats = self.model.seen.get(verb, {})
                for flat in [f for f in flats if f not in fresh and all(f[i] == flat_of(old)[i] for i in places)]:
                    del flats[flat]
            self._hold(self.model.seen, self.model.met)
        self.late.clear()
        self.right.clear()

    def report(self) -> dict:
        return {"habit": {k: round(v, 2) for k, v in self.habit.items()}, "won": self.won, "alarms": self.alarms,
                "letter": self.letter_size, "held": sum(len(f) for f in self.model.seen.values()),
                "capital": {v: [round(c, 2) for c in cs] for v, cs in getattr(self.model, "capital", {}).items()},
                "kin": round(sum(self.kin) / len(self.kin), 2) if self.kin else None}
