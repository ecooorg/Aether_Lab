"""T8 The experimenter: lives in the world of devices, chooses what to try, and recognises parts it has met before.

A device has two inputs and hides how it is made. The agent keeps all explanations that agree with what it saw (one
known
part working on two others) and tries the inputs on which they differ most. Choice of its own: the next experiment.
Accumulates: a catalogue of parts found in devices it understood, so that later devices are made of known things.
Early sign of failure: the hundredth device needs as many experiments as the first.
Without: the catalogue holds only the shortest functions; nothing found is added.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from tournament import lang3
from tournament.bench import PROBES
from tournament.workshop import templates

from .common import Worker
from .laws import NONE, apply

PLACES = [(x, y) for x in (0, 1, 2, 3, 5, 8, 13, 27) for y in (0, 1, 2, 4, 7, 11, 19)] + [
    (60, 7),
    (59, 60),
    (31, 44),
    (6, 53),
]


def run(text: str, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    stack: list[np.ndarray] = []
    for c in text:
        if c in "ABC":
            stack.append(np.full(x.shape, "ABC".index(c), np.int64))
        elif c in "KL":
            stack.append(x if c == "K" else y)
        else:
            b, a = stack.pop(), stack.pop()
            stack.append(apply(c, a, b))
    return stack[0]


def simple(longest: int, most: int) -> list[str]:
    """The shortest different functions of two values without loops."""
    x, y = (np.array(c, np.int64) for c in zip(*PLACES, strict=True))
    by: dict[int, list[tuple[str, np.ndarray]]] = {1: [(c, run(c, x, y)) for c in "ABCKL"]}
    seen, made = {v.tobytes() for _, v in by[1]}, [t for t, _ in by[1]]
    for size in range(3, longest + 1, 2):
        by[size] = []
        for left in range(1, size - 1, 2):
            for a, va in by[left]:
                for b, vb in by[size - 1 - left]:
                    for op in "DEFGH":
                        v = apply(op, va, vb)
                        if v.tobytes() not in seen and (v != NONE).mean() > 0.6:
                            seen.add(v.tobytes())
                            by[size].append((a + b + op, v))
                            made.append(a + b + op)
                            if len(made) >= most:
                                return made
    return made


class Participant(Worker):
    OUTER, INNER = 110, 130

    def begin(self, world, clock):
        self.found: list[str] = self.stored.get("found", [])
        self.parts: list[str] = self.stored.get("parts", [])
        self.used: list[int] = self.stored.get("used", [])  # experiments for every device understood, in order
        self.x, self.y = (np.array(c, np.int64) for c in zip(*PLACES, strict=True))
        self.short = simple(5, 4000)
        self.settle()

    def settle(self):
        known = [] if self.without else self.parts
        both = [t for t in self.short if "K" in t and "L" in t]
        self.outer = list(dict.fromkeys(known[: self.OUTER] + both))[: self.OUTER]
        self.inner = list(dict.fromkeys(["K", "L"] + known[: self.INNER - 30] + self.short))[: self.INNER]
        self.values = np.stack([run(t, self.x, self.y) for t in self.inner])

    def explain(self, seen: list[tuple[int, int]]) -> list[tuple[int, int, int]]:
        """All (outer, inner, inner) that agree with the experiments (place, output) so far."""
        n = len(self.inner)
        left, right = np.repeat(np.arange(n), n), np.tile(np.arange(n), n)
        made = []
        for o, text in enumerate(self.outer):
            a, b = left, right
            for place, output in seen:
                same = run(text, self.values[a, place], self.values[b, place]) == output
                a, b = a[same], b[same]
                if len(a) == 0:
                    break
            made += [(o, int(i), int(j)) for i, j in zip(a[:300], b[:300], strict=True)]
        return made

    def outputs(self, explanations) -> np.ndarray:
        return np.stack([run(self.outer[o], self.values[i], self.values[j]) for o, i, j in explanations])

    def understand(self, world, task, clock) -> tuple[str, bool] | None:
        seen: list[tuple[int, int]] = []
        tried: set[int] = set()

        def experiment(place: int) -> None:
            tried.add(place)
            output = world.probe(task.id, *PLACES[place])
            if output is not None:
                seen.append((place, output))

        for place in (PLACES.index((5, 4)), PLACES.index((13, 7)), PLACES.index((3, 11)), PLACES.index((27, 2))):
            experiment(place)
        if len(seen) < 2:
            return None
        left = self.explain(seen)
        while left:
            pool = left if len(left) <= 400 else self.rng.sample(left, 400)
            table = self.outputs(pool)
            open_places = [p for p in range(len(PLACES)) if p not in tried]
            spread = [max(Counter(table[:, p].tolist()).values()) for p in open_places]
            if min(spread) == len(pool) or len(tried) >= PROBES:
                break
            place = self.pick(open_places, [-s for s in spread])  # where the largest agreeing group is smallest
            experiment(place)
            if seen[-1][0] == place:
                now = seen[-1][1]
                left = [
                    e
                    for e in left
                    if run(self.outer[e[0]], self.values[e[1], [place]], self.values[e[2], [place]])[0] == now
                ]
        if not left:
            return None
        write = lambda e: "".join(  # noqa: E731
            self.inner[e[1]] if c == "K" else self.inner[e[2]] if c == "L" else c for c in self.outer[e[0]]
        )
        best = min(map(write, left[:2000]), key=lambda t: (len(t), t))
        self.effort = len(tried)
        return best, len({row.tobytes() for row in self.outputs(left[:200])}) == 1

    def live(self, world, clock):
        self.exam = False
        self.begin(world, clock)
        for number, task in enumerate(world.tasks):
            if clock.left < 2:
                break
            made = self.understand(world, task, clock)
            if made and world.answer(task.id, made[0]) == "right":
                self.found.append(made[0])
                self.used.append(self.effort)
                self.right[made[0]] = 1
            if number % 25 == 24:
                self.study()

    def study(self):
        """Parts that several understood devices share, their open places read as the two inputs."""
        if self.without or len(self.found) < 8:
            return
        ranked = templates(self.found[-1500:], 600, 9)
        parts = [
            t.replace("p", "K").replace("q", "L") for _, t in ranked if "p" in t and ("q" in t or "L" in t or "K" in t)
        ]
        self.parts = [t for t in dict.fromkeys(parts) if lang3.valid(t) and "K" in t and "L" in t][:200]
        self.settle()

    def solve(self, world, clock):
        self.exam = True
        self.begin(world, clock)
        made = {}
        for task in world.tasks:
            if clock.left < 1.5:
                break
            one = self.understand(world, task, clock)
            if one:
                made[task.id] = one
        return made

    def keep(self):
        return {"found": self.found[-3000:], "parts": self.parts, "used": self.used}

    def ideas(self):
        return self.parts
