"""The agents of the island: the floor (acts at random), the ceiling (told the laws) and the first learner.

Every agent has the same outside: `act(senses)`, and for the exam `forecast(bench, target)` and
`attempt(bench, target, left)`, which learn nothing. `changed` is its own word that its body was altered.
"""

import random
from collections import deque

from . import world as w
from .bench import operations, plan
from .model import Model
from .physics import COOKED, FIRED, TWO_HANDED, VERBS, Thing

MOVES = list(w.DIRS)


class Random:
    changed = False

    def __init__(self, seed: int):
        self.rng = random.Random(f"random {seed}")
        self.exam_rng = random.Random(f"random exam {seed}")

    def act(self, senses):
        kind = self.rng.choice(["move"] * 6 + ["take", "put", "plant", *VERBS, "eat", "rest", "drink"])
        slot, other = self.rng.randrange(w.SLOTS), self.rng.randrange(w.SLOTS)
        if kind in ("move", "take"):
            return kind, self.rng.choice(MOVES)
        if kind in ("put", "plant"):
            return kind, slot, self.rng.choice(MOVES)
        if kind in TWO_HANDED:
            return kind, slot, other
        return (kind, slot) if kind in ("heat", "wet", "eat") else (kind,)

    def forecast(self, things, target):
        return self.exam_rng.random()

    def attempt(self, things, target, left):
        return self.exam_rng.choice(list(operations(things)))


class Explorer:
    """Walks, gathers, tries and remembers. What it knows of the laws is all that tells the learner from the ceiling."""

    changed = False
    acts = VERBS  # the acts it chains at the exam

    def __init__(self, seed: int, memory: bool = True, noise_guard: bool = True, goals: str = "own",
                 rote: bool = False):
        self.rng = random.Random(f"explorer {seed}")
        self.exam_rng = random.Random(f"explorer exam {seed}")  # an exam never changes how the life goes on
        self.aim = None  # (cell, give up at step): a goal is held until reached, gone or too old
        self.memory, self.noise_guard = memory, noise_guard
        self.goals, self.rote = goals, rote  # controls: goals drawn by chance; no model, only what was seen
        self.model = Model()
        self.food: dict[tuple[int, int], tuple[int, int]] = {}  # (colour, surface) -> strength given, harm later
        self.map: dict[tuple[int, int], tuple] = {}
        self.flicker: dict[tuple[int, int], int] = {}
        self.visited: set = set()
        self.walls: dict[tuple[int, int], int] = {}  # cell -> moves made when stepping into it last failed
        self.moves = 0
        self.effort: dict[str, deque] = {name: deque(maxlen=30) for name in MOVES}  # strength spent on late moves
        self.slips = [0] * w.SLOTS  # times a thing left a place in the bag with no act of the agent
        self.last = self.before = None
        self.eaten = None
        self.day = 1

    # -- knowledge ------------------------------------------------------------------------------------------------
    def apply(self, verb, a, b=None):
        if self.rote and not self.model.tried(verb, *((a,) if b is None else (a, b))):
            return a, b, "", 0.0
        return self.model.predict(verb, a, b)

    def learn(self, senses):
        if self.last is None:
            return
        kind, before = self.last[0], self.before
        if kind == "move":
            self.moves += 1
            if before["at"] == senses["at"] and senses["event"] != "collapsed":  # something unseen stands there
                dx, dy = w.DIRS[self.last[1]]
                self.walls[(senses["at"][0] + dx, senses["at"][1] + dy)] = self.moves
        if kind in VERBS:
            slots = self.last[1:]
            old = tuple(before["bag"][s] for s in slots)
            if senses["event"] != "collapsed":
                self.note(kind, old, tuple(senses["bag"][s] for s in slots))
        elif kind == "eat":
            thing = before["bag"][self.last[1]]
            gain = senses["strength"] - before["strength"]
            self.eaten = (senses["step"], (thing.colour, thing.surface))
            self.food[self.eaten[1]] = (gain, self.food.get(self.eaten[1], (0, 0))[1])
        elif kind == "move" and senses["at"] != before["at"]:
            self.effort[self.last[1]].append(before["strength"] - senses["strength"])
        if senses["event"] == "pain" and self.eaten and senses["step"] - self.eaten[0] <= 160:
            key = self.eaten[1]  # a cause that acted long before its effect
            self.food[key] = (self.food.get(key, (0, 0))[0], senses["damage"] - before["damage"])
        self._watch_body(senses)

    def note(self, verb, old, new):
        self.model.note(verb, old, new)

    def _watch_body(self, senses):
        """Its own word that the body is not what it was: a move that tires far more, or a grip that fails."""
        costs = sorted(sum(d) / len(d) for d in self.effort.values() if len(d) == d.maxlen)
        if len(costs) >= 3 and costs[-1] > 3 * costs[len(costs) // 2] + 0.5:
            self.changed = True
        kind, *rest = self.last
        touched = rest if kind in VERBS else [rest[0]] if kind in ("put", "plant", "eat") else []
        for slot in range(w.SLOTS):
            gone = self.before["bag"][slot] is not None and senses["bag"][slot] is None
            if gone and slot not in touched and senses["event"] != "collapsed":
                self.slips[slot] += 1
                if self.slips[slot] >= 2:
                    self.changed = True

    # -- the kept copy: the judge takes it, and gives it back when old tasks suffer --------------------------------
    def keep(self):
        return ({v: dict(seen) for v, seen in self.model.seen.items()},
                {v: set(met) for v, met in self.model.met.items()}, dict(self.food))

    def restore(self, kept):
        self.model = Model()
        self.model.seen = {v: dict(seen) for v, seen in kept[0].items()}
        self.model.met = {v: set(met) for v, met in kept[1].items()}
        self.food = dict(kept[2])

    def harm(self, rng):
        """A planted harmful change: what was observed gets the outcomes of other observations."""
        for seen in self.model.seen.values():
            keys, outcomes = list(seen), list(seen.values())
            rng.shuffle(outcomes)
            for key, outcome in zip(keys, outcomes, strict=True):
                if len(outcome) == len(seen[key]):
                    seen[key] = outcome
        self.model._trees.clear()
        self.model._cache.clear()

    # -- the exam: nothing is learned here ------------------------------------------------------------------------
    def forecast(self, things, target):
        found = plan(things, target, self.apply, 3, verbs=self.acts)
        if found is None:
            return 0.05
        chance, bench = 1.0, list(things)
        for verb, *slots in found:
            first, second, _, sure = self.apply(verb, *(bench[s] for s in slots))
            chance *= sure
            for slot, thing in zip(slots, (first, second), strict=False):
                bench[slot] = thing
        return chance

    def attempt(self, things, target, left):
        found = plan(things, target, self.apply, min(left, 3), verbs=self.acts)
        if found:
            return found[0]
        options = list(operations(things, self.acts))
        return max(options, key=lambda o: (self.novelty(o, things), self.exam_rng.random()))

    # -- the life -------------------------------------------------------------------------------------------------
    def novelty(self, operation, bag):
        """How much an act could teach: what it shows that was never tried together, and how unsure its outcome is."""
        verb, *slots = operation
        inputs = [bag[s] for s in slots]
        if self.goals == "chance":
            return self.rng.random() * 0.9  # any act is as good as any other
        if self.model.tried(verb, *inputs):
            return 0.0
        first, second, _, sure = self.apply(verb, *inputs)
        changes = [first, second][: len(inputs)] != inputs
        return 2 * self.model.uncovered(verb, *inputs) + 0.5 * (1.0 - sure) + (0.3 if changes else 0.0)

    def act(self, senses):
        if senses["day"] != self.day:
            self.day = senses["day"]
            if not self.memory:
                self.model, self.food = Model(), {}
        self.learn(senses)
        self.look(senses)
        action = self.choose(senses)
        self.last, self.before = action, senses
        return action

    def look(self, senses):
        x, y = senses["at"]
        radius = 3 if senses["night"] else 5
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                cell = (x + dx, y + dy)
                label = senses["seen"].get(cell)
                if label is None:
                    self.map.pop(cell, None)
                    continue
                old = self.map.get(cell)
                if label[0] == "thing" and old and old[0] == "thing" and old[1] != label[1]:
                    self.flicker[cell] = self.flicker.get(cell, 0) + 1
                self.map[cell] = label

    def noisy(self, cell):
        return self.noise_guard and self.flicker.get(cell, 0) >= 3

    def path(self, start, goal):
        """The first move towards a cell beside `goal` (or onto it when it is free), or None."""
        blocked = {c for c, label in self.map.items() if label[0] not in ("shelter", "soil", "cave")}
        blocked |= {c for c, since in self.walls.items() if self.moves - since < 400}  # a gate may open later
        onto = goal not in blocked
        queue, seen = deque([(start, None)]), {start}
        while queue:
            (x, y), first = queue.popleft()
            if (onto and (x, y) == goal) or (not onto and abs(x - goal[0]) + abs(y - goal[1]) == 1):
                return ("move", first) if first else ("arrived",)
            for name, (dx, dy) in w.DIRS.items():
                cell = (x + dx, y + dy)
                if cell not in seen and cell not in blocked and 0 < cell[0] < w.SIZE - 1 and 0 < cell[1] < w.SIZE - 1:
                    seen.add(cell)
                    queue.append((cell, first or name))
        return None

    def towards(self, senses, goal):
        step = self.path(senses["at"], goal)
        return step if step and step[0] == "move" else None

    def side(self, senses, goal):
        x, y = senses["at"]
        return next((n for n, (dx, dy) in w.DIRS.items() if (x + dx, y + dy) == goal), None)

    def wander(self):
        return "move", self.rng.choice(MOVES)

    def good_food(self, thing):
        gain, harm = self.food.get((thing.colour, thing.surface), (None, 0))
        return gain is not None and gain > 0 and harm == 0

    def wanted_again(self, thing) -> bool:
        return True

    def worth_tasting(self, thing) -> bool:
        return (thing.colour, thing.surface) not in self.food

    def choose(self, senses):
        bag = senses["bag"]
        held = [i for i, t in enumerate(bag) if t is not None]
        if senses["strength"] < 60:
            for i in held:
                if self.good_food(bag[i]):
                    return "eat", i
        if senses["strength"] < 70:  # try a thing never eaten: the only way to learn what feeds
            for i in held:
                if self.worth_tasting(bag[i]):
                    return "eat", i
        if senses["strength"] < 15 or (senses["damage"] > 60 and senses["night"]):
            return self.towards(senses, w.SHELTER) or ("rest",)
        here = {"heat": senses["heat"], "wet": senses["water"]}
        usable = [o for o in operations(bag) if here.get(o[0], True)]
        if usable:
            best = max(usable, key=lambda o: (self.novelty(o, bag), self.rng.random()))
            if self.novelty(best, bag) > 0.45:
                return best
        return self.errand(senses) or self.gather(senses)

    def errand(self, senses):
        """Carry what has not been heated to heat, what has not been wetted to water, and try the special places."""
        bag = senses["bag"]
        for verb, place in (("heat", w.SPRING), ("wet", w.POND)):
            if verb == "wet" and senses["night"]:
                continue
            waiting = [i for i, t in enumerate(bag) if t is not None and self.novelty((verb, i), bag) > 0.9]
            if waiting:
                return self.towards(senses, place) or (None if senses["heat"] or senses["water"] else self.wander())
        for place in (w.GATE, w.BASIN, w.SOIL):
            for i, thing in enumerate(bag):
                if thing is None or (place, thing) in self.visited:
                    continue
                side = self.side(senses, place)
                step = None if side else self.towards(senses, place)
                if side or not step:
                    self.visited.add((place, thing))
                if side:
                    return ("plant" if place == w.SOIL else "put"), i, side
                if step:
                    return step
        return None

    def interest(self, thing: Thing, bag=()) -> float:
        """How much is still to be learned from a thing, alone and beside what is carried."""
        if self.goals == "chance":
            return 2 * self.rng.random()
        score = sum(self.model.uncovered(verb, thing) for verb in ("heat", "wet"))
        others = [t for t in bag if t is not None and t != thing]
        for verb in TWO_HANDED:
            pairs = [max(self.model.uncovered(verb, thing, t), self.model.uncovered(verb, t, thing)) for t in others]
            score += max(pairs, default=1.0)
        score += 0.5 * ((thing.colour, thing.surface) not in self.food) + 0.1 * (thing.surface in (FIRED, COOKED))
        return score + 0.05

    def gather(self, senses):
        bag, at = senses["bag"], senses["at"]
        for cell, label in self.map.items():
            if label[0] == "crop" and None in bag:
                side = self.side(senses, cell)
                if side:
                    return "take", side
        if None not in bag:
            worth = [self.interest(t, bag) for t in bag]
            worst = min(range(w.SLOTS), key=worth.__getitem__)
            better = any(label[0] == "thing" and not self.noisy(cell) and label[1] not in bag
                         and self.wanted_again(label[1]) and self.interest(label[1], bag) > worth[worst] + 0.3
                         for cell, label in self.map.items())
            free = [n for n, (dx, dy) in w.DIRS.items() if (at[0] + dx, at[1] + dy) not in self.map]
            return ("put", worst, self.rng.choice(free)) if better and free else self.wander()
        have = {t for t in bag if t is not None}
        if self.aim:  # keep to the chosen thing: choosing anew at every step only walks to and fro
            cell, until = self.aim
            label = self.map.get(cell)
            if label and label[0] == "thing" and label[1] not in have and senses["step"] < until:
                side = self.side(senses, cell)
                step = None if side else self.towards(senses, cell)
                if side:
                    self.aim = None
                    return "take", side
                if step:
                    return step
            self.aim = None
        options = [(cell, label[1]) for cell, label in self.map.items()
                   if label[0] == "thing" and not self.noisy(cell) and label[1] not in have
                   and self.wanted_again(label[1])]
        options.sort(key=lambda o: self.interest(o[1], bag) - 0.08 * (abs(o[0][0] - at[0]) + abs(o[0][1] - at[1])),
                     reverse=True)
        for cell, _ in options[:5]:
            side = self.side(senses, cell)
            if side:
                return "take", side
            step = self.towards(senses, cell)
            if step:
                self.aim = (cell, senses["step"] + 40)
                return step
            self.map.pop(cell, None)
        return self.wander()


class Told(Explorer):
    """The ceiling: the same body and habits, but the true laws, and it aims at every law not yet brought about."""

    def __init__(self, seed: int, laws):
        super().__init__(seed)
        self.laws, self.done = laws, set()

    def apply(self, verb, a, b=None):
        first, second, law = self.laws.apply(verb, a, b)
        return first, second, law, 1.0

    def novelty(self, operation, bag):
        verb, *slots = operation
        law = self.laws.apply(verb, *(bag[s] for s in slots))[2]
        return 1.0 if law and law not in self.done else 0.0

    def note(self, verb, old, new):
        self.done.add(self.laws.apply(verb, *old)[2])

    def good_food(self, thing):
        gain, harm = self.laws.feeds(thing)
        return gain > 0 and harm == 0

    def interest(self, thing, bag=()):
        wanted = 0.1
        for other in (thing, Thing(0, 0, 0)):
            for verb in VERBS:
                law = self.laws.apply(verb, thing, other if verb in TWO_HANDED else None)[2]
                wanted += bool(law) and law not in self.done
        return wanted
