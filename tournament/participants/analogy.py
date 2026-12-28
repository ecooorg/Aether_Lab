"""T9 Analogy: what turned one right program into another is tried on a third.

Two right programs that differ in one part give a replacement "this part becomes that one". Accumulates: replacements
with
what came of them, and right programs to use them on. The number of steps is one or two for each trial.
A simplification: replacements are chosen by past success, not by how the numbers of two sequences differ.
Early sign of failure: replacements learned early are right no more often than random new parts.
Without: the same places get a random new part.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from tournament.workshop import Weights, spans

from .common import STEPS, Worker


class Participant(Worker):
    MOST = 6000

    def begin(self, world, clock):
        self.worth = {tuple(k.split(">")): v for k, v in self.stored.get("worth", {}).items()}
        self.draws = Weights(leaf=0.5)
        self.settle()

    def settle(self):
        """Finds pairs of right programs that are equal but for one part."""
        places: dict[tuple[str, str], set[str]] = defaultdict(set)
        for text in sorted(self.right, key=len)[:12_000]:
            if len(text) > 40:
                continue
            for end, start in enumerate(spans(text)):
                if end + 1 - start <= 12:
                    places[text[:start], text[end + 1 :]].add(text[start : end + 1])
        seen: Counter[tuple[str, str]] = Counter()
        for parts in places.values():
            if 2 <= len(parts) <= 60:
                for a in parts:
                    for b in parts:
                        if a != b:
                            seen[a, b] += 1
        for pair, _ in seen.most_common(self.MOST):
            self.worth.setdefault(pair, [0, 0, 0])
        for pair, n in seen.items():
            if pair in self.worth:
                self.worth[pair][2] = n
        self.edits = sorted(self.worth, key=self.value, reverse=True)[: self.MOST]
        self.values = [self.value(e) for e in self.edits]
        self.parents = [p for p in self.right if len(p) <= 60]

    def value(self, pair) -> float:
        right, wrong, seen = self.worth[pair]
        return (right + 0.3 * min(seen, 30) + 0.1) / (right + wrong + 6)

    def round(self, world, tasks, number, clock):
        if not self.edits or len(self.parents) < 20 or (not self.exam and number % 4 == 0):
            return tasks.draw(self.draws, STEPS, self.seeded(number))
        return tasks.edit(
            self.parents, self.edits, self.values, self.draws, STEPS, self.seeded(number), chance=self.without
        )

    def credit(self, hit, right):
        if hit[2] >= 0 and not self.without:
            self.worth[self.edits[hit[3]]][not right] += 1

    def learn(self, clock):
        self.settle()

    def keep(self):
        best = sorted(self.worth, key=self.value, reverse=True)[: 2 * self.MOST]
        return {"worth": {">".join(k): self.worth[k] for k in best}}
