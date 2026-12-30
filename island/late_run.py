"""Lives on the island with causes that act days later: `python -m island.trial --island late ...`.

Floor (random), ceiling (told the laws; it buries each surface once and fetches what comes up), a guesser (told all but
which surface ripens into which: what naming the act without the cause is worth) and any learner as it is. The exam is
the far island's, unchanged, and the part `late` beside it (`late_exam.py`). The bars are in `late_judge.py`.
"""

from . import far_run
from . import world as w
from .bench import operations, plan, ranking_score
from .late_exam import LIMIT, late_tasks
from .late_laws import LATE_VERBS, RIPE
from .late_world import PIT, SHELF, LateIsland

_made: dict = {}


def tasks_of(seed: int) -> list:
    if seed not in _made:
        _made[seed] = late_tasks(seed)
    return _made[seed]


class LateRandom(far_run.FarRandom):
    def attempt(self, things, target, left):
        return self.exam_rng.choice(list(operations(things, LATE_VERBS)))


class LateTold(far_run.FarTold):
    verbs = LATE_VERBS

    def attempt(self, things, target, left):
        found = plan(things, target, self.final.apply, min(left, 3), limit=LIMIT, verbs=self.verbs)
        return found[0] if found else next(operations(things, self.verbs))

    def forecast(self, things, target):
        return 1.0 if plan(things, target, self.final.apply, 3, limit=LIMIT, verbs=self.verbs) is not None else 0.0

    def errand(self, senses):
        bag, waiting = senses["bag"], self.map.get(SHELF)
        if waiting and waiting[0] == "thing" and waiting[1].surface in RIPE and None in bag:
            step = self._reach(senses, SHELF, lambda side: ("take", side))
            if step:
                return step
        for slot, thing in enumerate(bag):
            if thing is not None and thing.surface in self.laws.ripens and thing.surface not in self.done:
                def bury(side, s=slot, surface=thing.surface):
                    self.done.add(surface)  # only when it does reach the pit
                    return "put", s, side

                step = self._reach(senses, PIT, bury)
                if step:
                    return step
                break
        return super().errand(senses)


class LateGuesser(LateTold):
    """At the exam it believes a ripening that is wrong for every surface."""

    def __init__(self, seed: int, laws):
        super().__init__(seed, laws)
        for surfaces in self.final.surfaces:
            right = [self.final.ripens[s] for s in surfaces]
            self.final.ripens.update(zip(surfaces, right[1:] + right[:1], strict=True))


def make(arm: str, seed: int, island: LateIsland, learner: str):
    if arm == "random":
        return LateRandom(seed)
    if arm in ("told", "guesser"):
        return (LateTold if arm == "told" else LateGuesser)(seed, island.laws)
    return far_run.make(arm, seed, island, learner)


def exam(agent, island: LateIsland, seed: int) -> dict:
    out = far_run.exam(agent, island, seed)
    set_, laws = tasks_of(seed), island.laws.after_the_turn()
    forecasts = [agent.forecast(tuple(t.things), t.target) for t in set_]
    passed = [t.solved_by(agent.attempt, laws) for t in set_]
    return out | {"late": round(sum(passed) / len(passed), 3), "late_ranking": ranking_score(forecasts, passed)}


def life(arm: str, seed: int, change: str | None = None, days: int = w.WEEK, learner: str = "first") -> dict:
    return far_run.life(arm, seed, change, days, learner, ground=("late", LateIsland, make, exam))


__all__ = ["LateGuesser", "LateRandom", "LateTold", "exam", "life"]
