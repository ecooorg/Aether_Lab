"""T3 A growing language of fixed size: parts that many right programs share become words, with places left open.

Accumulates: words with up to two inputs, at most forty; a new one must save more letters than the one it replaces.
Programs are then drawn from habits over letters and words, so what once took many letters takes one.
Early sign of failure: after the first quarter of life new words are not used in new right programs.
Without: no words; habits over single letters are still learned.
"""

from __future__ import annotations

from tournament.workshop import Weights, templates

from .common import STEPS, Worker


class Participant(Worker):
    WORDS = 40

    def begin(self, world, clock):
        self.words = self.stored.get("words", [])
        self.settle()

    def settle(self):
        base = Weights([] if self.without else self.words, leaf=0.5)
        self.weights = base.learned(Weights.counts(self.right, lambda t: 1.0), 60.0) if self.right else base

    def learn(self, clock):
        programs = sorted(self.right, key=len)[-1500:] + sorted(self.right, key=len)[:500]
        if not self.without and len(programs) > 20:
            chosen: list[str] = []
            for _, text in templates(sorted(set(programs)), 400):
                if sum(text in other or other in text for other in chosen) < 3:
                    chosen.append(text)
                if len(chosen) == self.WORDS:
                    break
            self.words = chosen
        self.settle()

    def round(self, world, tasks, number, clock):
        return tasks.draw(self.weights, STEPS, self.seeded(number), 60)

    def keep(self):
        return {"words": self.words}

    def ideas(self):
        return [w.replace("p", "K").replace("q", "L") for w in self.words] + super().ideas()[: 200 - len(self.words)]
