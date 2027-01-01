"""Theories of an island: a few rules over named kinds of values that all acts share.

A rule says which effect an act has when the values at some places belong to some kinds; the first rule that fits tells
the outcome, and where none fits nothing happens. A kind ("brittle", had it a name) is a set of values of one feature
and may serve in many rules, so what one act shows about a value is known for the others too. Short theories are
likelier than long ones, and a theory that gets a case wrong is very unlikely.

`Theories` keeps several of them through a life. Each is changed a little at random and keeps the change when it tells
what was seen better or shorter (a Markov chain), so where the memory does not settle a question they differ. A theory
may also hold that an act changed its law at some moment: what was seen before is then told by the old kinds.

It is told no law, no place that matters and nothing of other islands, only this form of laws. Written by the assistant.
"""

import math
import random

from .ideas import things_of
from .model import merge
from .physics import VERBS
from .second import carried_out, effects_of, quiet

VALUES = (6, 7, 9)  # colours, shapes and surfaces a thing of the first island can show; more are counted when seen
WRONG = 5e-6  # how likely a case is that the theory gets wrong
SHORT = 0.4  # how much the length of a theory weighs against what it tells
TURN = 5.0  # what it costs to hold that an act changed its law
MOVED = 3.0  # and each value that went from one kind to another then
MILD = 3.0  # theories worse than the best by this much still have a say of 1/e
CHAINS, STEPS, MANY_STEPS, KEPT = 6, 250, 2500, 4
ANEW, LONG = 12, 10_000  # theories begun from nothing each night, and how long each is thought over
SURE = 0.97  # the most a forecast of something never tried is trusted
UNSEEN = 0.9  # and each value never seen in such an outcome takes a tenth away


class Record:
    """What was seen of one act, as sets of cases written as bits."""

    def __init__(self, items: list, sizes: list):
        self.items, self.count = items, len(items)
        self.effects = effects_of(items)[0]
        self.width = len(items[0][0])
        self.having = [[0] * sizes[place % 3] for place in range(self.width)]  # place -> value -> cases
        self.moves = [0] * len(self.effects)  # effect -> cases that it would change
        self.right = [0] * len(self.effects)  # effect -> cases whose outcome it tells
        self.still = 0  # cases in which nothing happened
        self.all = (1 << self.count) - 1
        self._covered: dict = {}
        for number, (flat, told) in enumerate(items):
            bit, inputs = 1 << number, things_of(flat)
            for place, value in enumerate(flat):
                self.having[place][value] |= bit
            after = inputs if quiet(told) else carried_out(inputs, told)
            if after == inputs:
                self.still |= bit
            for n, effect in enumerate(self.effects):
                made = carried_out(inputs, effect)
                if made != inputs:
                    self.moves[n] |= bit
                if made == after:
                    self.right[n] |= bit

    def covered(self, place: int, kind: int) -> int:
        """Cases whose value at this place is of this kind."""
        key = place, kind
        if key not in self._covered:
            found = 0
            for value, cases in enumerate(self.having[place]):
                if kind >> value & 1:
                    found |= cases
            self._covered[key] = found
        return self._covered[key]


def records(seen: dict) -> tuple[dict, list]:
    """(act -> Record, how many values each feature has) of a memory."""
    acts = {verb: list(flats.items()) for verb, flats in seen.items() if verb in VERBS and flats}
    sizes = list(VALUES)
    for items in acts.values():
        for flat, _ in items:
            for place, value in enumerate(flat):
                sizes[place % 3] = max(sizes[place % 3], value + 1)
    return {verb: Record(items, sizes) for verb, items in acts.items()}, sizes


def used(rules: dict) -> set:
    return {kind for told in rules.values() for _, conditions in told for kind in conditions.values()}


class Theory:
    """`rules[act]` = [(effect, {place: name of a kind})], the first that fits counts; `kinds[name]` = (feature, set of
    values as bits); `turned[act]` = (number of cases before its law changed, {name: the set it was then})."""

    def __init__(self, dice: random.Random):
        self.dice, self.acts, self.sizes = dice, {}, list(VALUES)
        self.rules, self.kinds, self.turned, self.fit = {}, {}, {}, {}
        self.names, self.score = 0, 0.0

    # -- how good it is -------------------------------------------------------------------------------------------
    def told_right(self, record: Record, rules: list, kinds: dict, left: int) -> int:
        right = 0
        for effect, conditions in rules:
            fits = left & record.moves[effect]
            for place, name in conditions.items():
                if not fits:
                    break
                fits &= record.covered(place, kinds[name][1])
            right += (fits & record.right[effect]).bit_count()
            left &= ~fits
        return right + (left & record.still).bit_count()

    def fitting(self, act: str, rules: list, kinds: dict, turned: dict) -> float:
        record = self.acts[act]
        if act in turned:
            moment, before = turned[act]
            early = (1 << moment) - 1
            then = {**kinds, **{name: (kinds[name][0], was) for name, was in before.items() if name in kinds}}
            right = (self.told_right(record, rules, then, early)
                     + self.told_right(record, rules, kinds, record.all & ~early))
        else:
            right = self.told_right(record, rules, kinds, record.all)
        return right * math.log(1 - WRONG) + (record.count - right) * math.log(WRONG / 3)

    def shortness(self, rules: dict, kinds: dict, turned: dict) -> float:
        out, named = 0.0, [0, 0, 0]
        for _, before in turned.values():
            out -= (TURN + sum(MOVED * (was ^ kinds[name][1]).bit_count() for name, was in before.items()
                               if name in kinds)) / SHORT
        for name in used(rules):
            feature, kind = kinds[name]
            named[feature] += 1
            out -= math.log(self.sizes[feature] + 1) + math.log(math.comb(self.sizes[feature], kind.bit_count()))
        for act, told in rules.items():
            for _, conditions in told:
                out -= 1.5 + math.log(len(self.acts[act].effects))
                for name in conditions.values():
                    out -= math.log(self.acts[act].width) + math.log(1 + named[kinds[name][0]]) + 0.5
        return SHORT * out

    def worth(self) -> float:
        return self.shortness(self.rules, self.kinds, self.turned) + sum(self.fit.values())

    # -- how it is changed ----------------------------------------------------------------------------------------
    def name(self, kinds: dict, feature: int, kind: int) -> int:
        self.names += 1
        kinds[self.names] = feature, kind
        return self.names

    def drawn(self, record: Record, kinds: dict, place: int, effect: int) -> int:
        """A kind for this place: one already named, or what the cases of this effect suggest."""
        dice, feature = self.dice, place % 3
        known = [name for name, (f, _) in kinds.items() if f == feature]
        if known and dice.random() < 0.5:
            return dice.choice(known)
        hits = record.right[effect] & record.moves[effect]
        misses = record.all & record.moves[effect] & ~record.right[effect]
        kind = 0
        for value, cases in enumerate(record.having[place]):
            if cases & hits:
                kind |= 1 << value
            elif not cases & misses and dice.random() < 0.4:
                kind |= 1 << value
        if dice.random() < 0.3 or not kind:
            hit = [value for value, cases in enumerate(record.having[place]) if cases & hits]
            if hit and dice.random() < 0.7:
                kind = 1 << dice.choice(hit)
        return self.name(kinds, feature, kind or 1 << dice.randrange(self.sizes[feature]))

    def changed(self):
        """(rules, kinds, acts touched, turned) after one change at random, or None."""
        dice, act = self.dice, self.dice.choice(list(self.acts))
        if dice.random() < 0.12:
            return self.turn(act)
        wrong = [a for a in self.acts if self.fit.get(a, 0.0) < -2]
        if wrong and dice.random() < 0.3:
            return self.repaired(dice.choice(wrong))
        record, rules, kinds = self.acts[act], dict(self.rules), dict(self.kinds)
        own = [(effect, dict(conditions)) for effect, conditions in rules[act]]
        places, touched, chance = range(record.width), {act}, dice.random()
        if chance < 0.40 and kinds:  # a value joins or leaves a kind, wherever the kind is used
            name = dice.choice(list(kinds))
            feature, kind = kinds[name]
            kind ^= 1 << dice.randrange(self.sizes[feature])
            if dice.random() < 0.25:
                kind ^= 1 << dice.randrange(self.sizes[feature])
            touched = {a for a, told in rules.items() if any(name in c.values() for _, c in told)}
            if not kind or not touched:
                return None
            kinds[name] = feature, kind
        elif chance < 0.52 and record.effects:  # a rule more
            effect = dice.randrange(len(record.effects))
            chosen = dice.sample(places, dice.choice((1, 1, 2) if record.width == 3 else (1, 2, 2, 3)))
            at = dice.randrange(len(own) + 1)
            own.insert(at, (effect, {place: self.drawn(record, kinds, place, effect) for place in chosen}))
        elif chance < 0.60 and own:
            own.pop(dice.randrange(len(own)))
        elif chance < 0.72 and own:  # a condition more
            effect, conditions = dice.choice(own)
            free = [place for place in places if place not in conditions]
            if not free or len(conditions) >= 4:
                return None
            place = dice.choice(free)
            conditions[place] = self.drawn(record, kinds, place, effect)
        elif chance < 0.80 and own:
            _, conditions = dice.choice(own)
            if len(conditions) < 2:
                return None
            conditions.pop(dice.choice(list(conditions)))
        elif chance < 0.90 and own:  # another kind or another place for a condition
            effect, conditions = dice.choice(own)
            place = dice.choice(list(conditions))
            if dice.random() < 0.5:
                conditions.pop(place)
                place = dice.choice([p for p in places if p not in conditions])
            conditions[place] = self.drawn(record, kinds, place, effect)
        elif chance < 0.95 and own:  # a shared kind becomes one of its own
            _, conditions = dice.choice(own)
            place = dice.choice(list(conditions))
            conditions[place] = self.name(kinds, *kinds[conditions[place]])
        elif len(own) > 1:
            i, j = dice.sample(range(len(own)), 2)
            own[i], own[j] = own[j], own[i]
        else:
            return None
        rules[act] = own
        return rules, kinds, touched, self.turned

    def repaired(self, act: str):
        """One case told wrong: the rule that spoke is narrowed or split, or one that kept silent is widened."""
        dice, record, kinds = self.dice, self.acts[act], dict(self.kinds)
        own = [(effect, dict(conditions)) for effect, conditions in self.rules[act]]
        left, wrong = record.all, []
        for number, (effect, conditions) in enumerate(own):
            fits = left & record.moves[effect]
            for place, name in conditions.items():
                fits &= record.covered(place, kinds[name][1])
            left &= ~fits
            if fits & ~record.right[effect]:
                wrong.append((number, fits & ~record.right[effect]))
        if left & ~record.still:
            wrong.append((None, left & ~record.still))
        if not wrong:
            return None
        number, cases = dice.choice(wrong)
        case = dice.choice([n for n in range(record.count) if cases >> n & 1])
        flat = record.items[case][0]

        def named(feature: int, kind: int) -> int:
            same = [name for name, known in kinds.items() if known == (feature, kind)]
            return dice.choice(same) if same else self.name(kinds, feature, kind)

        if number is None:
            effects = [e for e in range(len(record.effects)) if (record.right[e] & record.moves[e]) >> case & 1]
            silent = [n for n, (effect, _) in enumerate(own) if effect in effects]
            if not silent:
                return None
            _, conditions = own[dice.choice(silent)]
            for place, name in conditions.items():
                if not kinds[name][1] >> flat[place] & 1:
                    conditions[place] = named(place % 3, kinds[name][1] | 1 << flat[place])
        else:
            effect, conditions = own[number]
            place = dice.randrange(record.width)
            value, hits = flat[place], record.right[effect] & record.moves[effect]
            for p, name in conditions.items():
                hits &= record.covered(p, kinds[name][1])
            met = 0
            for v, having in enumerate(record.having[place]):
                if having & hits:
                    met |= 1 << v
            if place in conditions:
                whole = kinds[conditions[place]][1]
            else:
                whole = (1 << self.sizes[place % 3]) - 1 if dice.random() < 0.5 else met | 1 << value
            kind = whole & ~(1 << value)
            if not kind:
                return None
            also = hits & record.having[place][value]
            own[number] = effect, {**conditions, place: named(place % 3, kind)}
            if also:  # right cases carry this value too: they get a rule of their own
                other, rest = dice.choice([p for p in range(record.width) if p != place]), 0
                for v, having in enumerate(record.having[other]):
                    if having & also and v != flat[other]:
                        rest |= 1 << v
                if rest:
                    second = dict(conditions)
                    if dice.random() < 0.3:
                        second[place] = named(place % 3, 1 << value)
                    second[other] = named(other % 3, rest)
                    own.insert(number + 1, (effect, second))
        return {**self.rules, act: own}, kinds, {act}, self.turned

    def turn(self, act: str):
        """The law of this act changed at some moment: then some values moved between its kinds."""
        dice, record, turned, kinds = self.dice, self.acts[act], dict(self.turned), dict(self.kinds)
        held, names = turned.get(act), sorted({n for _, conditions in self.rules[act] for n in conditions.values()})
        if not names or record.count < 4:
            return None
        chance, first = dice.random(), held is None
        if held and chance < 0.12:
            del turned[act]
        elif first or chance < 0.35:
            moment = dice.randrange(record.count // 3, record.count)
            if held and dice.random() < 0.5:
                moment = held[0] + dice.choice((-2, -1, 1, 2))
            if not 0 < moment < record.count:
                return None
            turned[act] = moment, dict(held[1]) if held else {}
        if act in turned and (chance >= 0.35 or first):
            moment, before = turned[act][0], dict(turned[act][1])
            name = dice.choice(names)
            feature, kind = kinds[name]
            bit = 1 << dice.randrange(self.sizes[feature])
            before.setdefault(name, kind)
            kinds[name] = feature, kind ^ bit or kind
            if dice.random() < 0.6:  # what leaves one kind often joins another
                other = dice.choice(names)
                if other != name and kinds[other][0] == feature:
                    kind = kinds[other][1]
                    before.setdefault(other, kind)
                    kinds[other] = feature, kind ^ bit or kind
            turned[act] = moment, {n: was for n, was in before.items() if n in kinds and was != kinds[n][1]}
        shared = {a for a, told in self.rules.items() if any(n in c.values() for _, c in told for n in names)}
        return self.rules, kinds, shared | {act}, turned

    def think(self, steps: int, hot: float) -> list:
        """Change after change; (score, rules, kinds, turned) as it stood at a few moments of the last part."""
        now, out, every = self.worth(), [], max(1, int(steps * 0.4 / KEPT))
        for step in range(steps):
            heat = max(1.0, hot * (1 - step / (0.5 * steps)))
            made = self.changed()
            if made:
                rules, kinds, touched, turned = made
                needed = used(rules)
                kinds = {name: kind for name, kind in kinds.items() if name in needed}
                turned = {act: (moment, {name: was for name, was in before.items() if name in kinds})
                          for act, (moment, before) in turned.items()}
                fit = dict(self.fit)
                for act in touched:
                    fit[act] = self.fitting(act, rules[act], kinds, turned)
                then = self.shortness(rules, kinds, turned) + sum(fit.values())
                if then >= now or self.dice.random() < math.exp((then - now) / heat):
                    self.rules, self.kinds, self.fit, self.turned, now = rules, kinds, fit, turned, then
            if step >= steps * 0.6 and step % every == 0:
                out.append((now, self.rules, self.kinds, self.turned))
        self.score = now
        return out

    def taken_over(self, other: "Theory") -> None:
        self.rules = {act: [(e, dict(c)) for e, c in told] for act, told in other.rules.items()}
        self.kinds, self.fit, self.turned = dict(other.kinds), dict(other.fit), dict(other.turned)
        self.names, self.score = max(self.names, other.names), other.score


class Theories:
    """Several theories kept through a life and gone over whenever something new was seen."""

    def __init__(self, chains: int = CHAINS, anew: int = ANEW):
        self.chains, self.anew = chains, anew
        self.held = [Theory(random.Random(f"0 {number}")) for number in range(chains)]
        self.acts: dict = {}
        self.count, self.nights = 0, 0

    def begin_anew(self) -> "View":
        """Theories from nothing, each thought over for long, beside those held: the best of all go on. A theory that
        grew with its first cases can be a dead end that small changes do not leave."""
        self.nights += 1
        sizes, thoughts = self.held[0].sizes, []
        new = [Theory(random.Random(f"night {self.nights} {number}")) for number in range(self.anew)]
        for theory in new:
            theory.acts, theory.sizes = self.acts, sizes
            theory.rules = {act: [] for act in self.acts}
            theory.fit = {act: theory.fitting(act, [], {}, {}) for act in self.acts}
            theory.think(LONG, 4.0)
        self.held = sorted((*self.held, *new), key=lambda theory: -theory.score)[:self.chains]
        for theory in self.held:
            thoughts += theory.think(STEPS, 1.0)
        return View(self.acts, thoughts)

    def revise(self, seen: dict) -> "View":
        acts, sizes = records(seen)
        moved = {}  # the numbers of the effects change when the memory does
        for act, record in acts.items():
            now, old = list(enumerate(record.effects)), self.acts[act].effects if act in self.acts else []
            moved[act] = {n: next((m for m, effect in now if merge(effect, was) is not None), None)
                          for n, was in enumerate(old)}
        places = {act: {flat: n for n, (flat, _) in enumerate(record.items)} for act, record in acts.items()}
        count = sum(record.count for record in acts.values())
        grown, self.count, thoughts = abs(count - self.count), count, []
        for theory in self.held:
            theory.acts, theory.sizes = acts, sizes
            theory.rules = {act: [(moved[act][effect], conditions) for effect, conditions in theory.rules.get(act, [])
                                  if moved[act].get(effect) is not None] for act in acts}
            needed = used(theory.rules)
            theory.kinds = {name: kind for name, kind in theory.kinds.items() if name in needed}
            turned = {}
            for act, (moment, before) in theory.turned.items():  # the moment stays, though cases were seen again since
                if act in acts:
                    early = self.acts[act].items[:moment]
                    since = sum(places[act].get(flat, n + 1) <= n and seen[act][flat] == told
                                for n, (flat, told) in enumerate(early))
                    if 0 < since < acts[act].count:
                        turned[act] = since, {name: was for name, was in before.items() if name in theory.kinds}
            fitted, theory.turned = theory.fit, turned
            theory.fit = {act: theory.fitting(act, theory.rules[act], theory.kinds, turned) for act in acts}
            lost = sum(min(0.0, theory.fit[act] - fitted.get(act, 0.0)) for act in acts)
            startled = lost < -3 or grown > 8
            thoughts += theory.think(MANY_STEPS if startled else STEPS, 3.0 if startled else 1.0)
        best = max(self.held, key=lambda theory: theory.score)
        for theory in self.held:
            if theory.score < best.score - 12:
                theory.taken_over(best)
        self.acts = acts
        return View(acts, thoughts)

    def keep(self) -> tuple:
        """Nothing in a theory is changed in place, so its parts are enough."""
        return self.acts, self.count, [
            (t.acts, t.sizes, t.rules, t.kinds, t.turned, t.fit, t.score, t.names) for t in self.held]

    def restore(self, kept: tuple) -> None:
        self.acts, self.count, parts = kept
        for theory, held in zip(self.held, parts, strict=True):
            (theory.acts, theory.sizes, theory.rules, theory.kinds, theory.turned, theory.fit, theory.score,
             theory.names) = held  # the names too: a new kind under a name in use would overwrite a known one


class View:
    """What the theories say together, for one state of the memory."""

    def __init__(self, acts: dict, thoughts: list):
        self.acts = acts
        top = max(score for score, *_ in thoughts)
        self.voices = [(math.exp(max(-30.0, (score - top) / MILD)), rules, kinds, turned)
                       for score, rules, kinds, turned in thoughts]
        self.whole = sum(voice[0] for voice in self.voices)
        self.best = max(self.voices, key=lambda voice: voice[0])
        self._told: dict = {}
        self._like: dict = {}
        self._numbers: dict = {}

    def stale(self, act: str, flat: tuple) -> bool:
        """Seen before the moment at which, as most theories hold, this act changed its law."""
        if not any(act in turned for *_, turned in self.voices):
            return False
        if act not in self._numbers:
            self._numbers[act] = {case: n for n, (case, _) in enumerate(self.acts[act].items)}
        number = self._numbers[act].get(flat)
        return number is not None and sum(
            say for say, _, _, turned in self.voices if act in turned and turned[act][0] > number) > 0.5 * self.whole

    def foretells(self, rules: dict, kinds: dict, act: str, flat: tuple) -> tuple:
        """What one theory says an act makes of its things."""
        inputs = things_of(flat)
        made = [carried_out(inputs, effect) for effect in self.acts[act].effects]
        return next((made[effect] for effect, conditions in rules[act] if made[effect] != inputs
                     and all(kinds[name][1] >> flat[place] & 1 for place, name in conditions.items())), inputs)

    def agreed(self, chain: list) -> float:
        """The share of the voices in which every step of a plan comes out as planned."""
        steps = [(act, tuple(value for thing in inputs for value in thing), outcome[:len(inputs)])
                 for act, inputs, outcome in chain if act in self.acts]
        return sum(say for say, rules, kinds, _ in self.voices if all(
            self.foretells(rules, kinds, act, flat) == after for act, flat, after in steps)) / self.whole

    def outcomes(self, act: str, flat: tuple) -> dict:
        """outcome -> how far it is trusted, for an act never tried or whose answer is stale."""
        if (act, flat) in self._told:
            return self._told[act, flat]
        inputs, record, votes = things_of(flat), self.acts[act], {}
        made = [carried_out(inputs, effect) for effect in record.effects]
        for say, rules, kinds, _ in self.voices:
            after = next((made[effect] for effect, conditions in rules[act] if made[effect] != inputs
                          and all(kinds[name][1] >> flat[place] & 1 for place, name in conditions.items())), inputs)
            votes[after] = votes.get(after, 0) + say
        out = {}
        for after, say in votes.items():
            cases = record.still if after == inputs else 0
            if after != inputs:
                for number, other in enumerate(made):
                    if other == after:
                        cases |= record.right[number] & record.moves[number]
            new = sum(not cases & record.having[place][value] if value < len(record.having[place]) else True
                      for place, value in enumerate(flat))
            out[after] = SURE * say / self.whole * UNSEEN**new
        self._told[act, flat] = out
        return out

    def unlike(self, act: str, flat: tuple, counting: list) -> float:
        """How unlike every case tried so far this one is, where the best theory says that something happens: 0 when a
        like thing was tried there, 1 when nothing like it was. `counting`: the places of each thing that may matter."""
        if act not in self.acts:
            return 0.0
        if (act, flat) in self._like:
            return self._like[act, flat]
        _, rules, kinds, _ = self.best
        inputs, record, out = things_of(flat), self.acts[act], 0.0
        for effect, conditions in rules[act]:
            if (not all(kinds[name][1] >> flat[place] & 1 for place, name in conditions.items())
                    or carried_out(inputs, record.effects[effect]) == inputs):
                continue
            for side, places in enumerate(counting):
                cases = record.moves[effect]
                for place, name in conditions.items():
                    if place // 3 != side:
                        cases &= record.covered(place, kinds[name][1])
                out = max(out, 1 - self.nearest(record, cases, flat, places))
            break
        self._like[act, flat] = out
        return out

    @staticmethod
    def nearest(record: Record, cases: int, flat: tuple, places: list) -> float:
        """The largest share of these features that one of the cases has in common with this thing."""
        alike = [0] * (len(places) + 1)  # alike[n]: cases that share at least n of the features looked at so far
        alike[0] = cases
        for place in places:
            value = flat[place]
            having = record.having[place][value] if value < len(record.having[place]) else 0
            for n in range(len(places), 0, -1):
                alike[n] |= alike[n - 1] & having
        return max(n for n in range(len(places) + 1) if alike[n] or n == 0) / len(places)

    def deciding(self, act: str, flat: tuple) -> list:
        """The values that, as the best theory says, decide what this act does."""
        if act not in self.acts:
            return []
        return [(act, place, flat[place]) for place in {p for _, c in self.best[1][act] for p in c}]
