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
from .late_world import LAG, PIT, SHELF, LateIsland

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

    def __init__(self, seed: int, laws):
        super().__init__(seed, laws)
        self.due: list = []  # steps at which what it buried comes up, oldest first

    def forecast(self, things, target):
        return 1.0 if plan(things, target, self.final.apply, 3, limit=LIMIT, verbs=self.verbs) is not None else 0.0

    def attempt(self, things, target, left):
        found = plan(things, target, self.final.apply, min(left, 3), limit=LIMIT, verbs=self.verbs)
        return found[0] if found else next(operations(things, self.verbs))

    def errand(self, senses):
        bag, now = senses["bag"], senses["step"]
        if self.due and now >= self.due[0] and None not in bag:  # it frees a hand for what has come up
            x, y = senses["at"]
            for name, (dx, dy) in w.DIRS.items():
                if (x + dx, y + dy) not in self.map and 0 < x + dx < w.SIZE - 1 and 0 < y + dy < w.SIZE - 1:
                    return "put", now % w.SLOTS, name
        if self.due and now >= self.due[0] and None in bag:  # it goes to the shelf whether it sees it or not
            def fetch(side):
                waiting = senses["seen"].get(SHELF)
                if waiting and waiting[0] == "thing":
                    self.due.pop(0)
                return "take", side

            step = self._reach(senses, SHELF, fetch)
            if step:
                return step
        for slot, thing in enumerate(bag):
            if thing is not None and thing.surface in self.laws.ripens and thing.surface not in self.done:
                def bury(side, s=slot, surface=thing.surface):
                    self.done.add(surface)  # only when it does reach the pit
                    self.due.append(now + LAG)
                    return "put", s, side

                step = self._reach(senses, PIT, bury)
                if step:
                    return step
                break
        return super().errand(senses)


class LateGuesser(LateTold):
    """It knows that the pit makes a ripe surface and not which surface ripens into which: at the exam it ripens one of
    the things with the target's colour and shape, and where it plans a chain it believes a wrong mapping."""

    def __init__(self, seed: int, laws):
        super().__init__(seed, laws)
        for surfaces in self.final.surfaces:
            right = [self.final.ripens[s] for s in surfaces]
            self.final.ripens.update(zip(surfaces, right[1:] + right[:1], strict=True))

    def attempt(self, things, target, left):
        if target.surface in RIPE:
            alike = [n for n, t in enumerate(things)
                     if t is not None and t[:2] == target[:2] and t.surface in self.laws.ripens]
            if alike:
                return "ripen", self.exam_rng.choice(alike)
        return super().attempt(things, target, left)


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
