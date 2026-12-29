"""What a learner holds about the laws: a small decision tree for every verb, grown from what its own acts changed.

It is told no law and no feature that matters. It is built knowing one thing about the form of laws: an output
feature stays, is taken from the other input, or becomes a fixed value.
"""

from .physics import Thing

SAME, OTHER = "same", "other"


def describe(before: tuple, after: tuple) -> tuple:
    """For each input slot: None if used up, else for each feature the ways in which the new value can be told."""
    out = []
    for slot, thing in enumerate(after):
        if thing is None:
            out.append(None)
            continue
        own, other = before[slot], before[1 - slot] if len(before) == 2 else None
        ways = []
        for f, value in enumerate(thing):
            found = set()
            if value == own[f]:
                found.add(SAME)
            if other is not None and value == other[f]:
                found.add(OTHER)
            if value != own[f]:
                found.add(value)
            ways.append(frozenset(found))
        out.append(tuple(ways))
    return tuple(out)


def merge(x: tuple | None, y: tuple | None):
    """The description that explains both, or None when there is none."""
    if x is None:
        return y
    joined = []
    for a, b in zip(x, y, strict=True):
        if (a is None) != (b is None):
            return None
        if a is None:
            joined.append(None)
            continue
        ways = tuple(p & q for p, q in zip(a, b, strict=True))
        if not all(ways):
            return None
        joined.append(ways)
    return tuple(joined)


def agree(samples):
    total = None
    for _, outcome in samples:
        total = merge(total, outcome)
        if total is None:
            return None
    return total


def grow(samples: list, width: int):
    """A leaf ('leaf', outcome, count) or a split ('split', feature, children). Later samples are newer."""
    whole = agree(samples)
    if whole is not None:
        return ("leaf", whole, len(samples))
    best = None
    for feature in range(width):
        groups: dict[int, list] = {}
        for sample in samples:
            groups.setdefault(sample[0][feature], []).append(sample)
        if len(groups) < 2:
            continue
        score = (sum(len(g) for g in groups.values() if agree(g) is not None) - len(groups), -len(groups))
        if best is None or score > best[0]:
            best = (score, feature, groups)
    if best is None:  # the same inputs gave two outcomes: the world has changed, believe the newest
        return ("leaf", samples[-1][1], 1)
    return ("split", best[1], {value: grow(group, width) for value, group in best[2].items()})


class Model:
    def __init__(self):
        self.seen: dict[str, dict[tuple, tuple]] = {}  # verb -> flat inputs -> description, oldest first
        self._trees: dict = {}
        self._cache: dict = {}
        self.met: dict[str, set] = {}  # verb -> feature values (or pairs of them across the two inputs) already tried

    @staticmethod
    def _marks(things):
        if len(things) == 1:
            return [(f, value) for f, value in enumerate(things[0])]
        return [(f, g, x, y) for f, x in enumerate(things[0]) for g, y in enumerate(things[1])]

    def uncovered(self, verb: str, *things) -> float:
        """Share of what these things show that no act of this verb has shown together before."""
        marks, met = self._marks(things), self.met.get(verb, ())
        return sum(mark not in met for mark in marks) / len(marks)

    def note(self, verb: str, before: tuple, after: tuple) -> bool:
        """Keep one observation; True when it contradicts what the model was sure of."""
        sure = self.predict(verb, *before)
        surprise = sure[3] >= 0.75 and tuple(sure[: len(before)]) != after
        flat = tuple(v for thing in before for v in thing)
        store = self.seen.setdefault(verb, {})
        store.pop(flat, None)
        store[flat] = describe(before, after)
        self.met.setdefault(verb, set()).update(self._marks(before))
        self._trees.pop(verb, None)
        self._cache = {k: v for k, v in self._cache.items() if k[0] != verb}
        return surprise

    def tried(self, verb: str, *things) -> bool:
        return tuple(v for thing in things for v in thing) in self.seen.get(verb, {})

    def predict(self, verb: str, a: Thing, b: Thing | None = None):
        """(what `a` becomes, what `b` becomes, '', confidence). Unknown: nothing changes, confidence 0."""
        key = (verb, a, b)
        if key not in self._cache:
            self._cache[key] = self._predict(verb, a, b)
        return self._cache[key]

    def _predict(self, verb, a, b):
        inputs = (a,) if b is None else (a, b)
        unknown = (a, b, "", 0.0)
        if verb not in self.seen:
            return unknown
        if verb not in self._trees:
            self._trees[verb] = grow(list(self.seen[verb].items()), 3 * len(inputs))
        node, flat = self._trees[verb], tuple(v for thing in inputs for v in thing)
        while node[0] == "split":
            node = node[2].get(flat[node[1]])
            if node is None:
                return unknown
        _, outcome, count = node
        after = []
        for slot, ways in enumerate(outcome):
            if ways is None:
                after.append(None)
                continue
            values = []
            for f, way in enumerate(ways):
                fixed = [w for w in way if isinstance(w, int)]
                if SAME in way:
                    values.append(inputs[slot][f])
                elif OTHER in way:
                    values.append(inputs[1 - slot][f])
                else:
                    values.append(fixed[0])
            after.append(Thing(*values))
        return (after[0], after[1] if b is not None else None, "", count / (count + 1))
