"""Lives on a far island: the floor (random), the ceiling (told the laws) and any learner of the first island as it is.

`python -m island.trial --island far --learners ideas.hard+hunger --lives random.none,told.none,learner.none ...`

A learner of the first island lives here unchanged: it knows nothing of the kiln and the bog. The bars and the marks
are in `far_judge.py`.
"""

import time

from . import world as w
from .agents import Random, Told
from .bench import operations, plan, ranking_score
from .far_exam import PARTS, far_tasks
from .far_laws import BOUND, FAR_VERBS
from .far_world import BOG, KILN, FarIsland
from .run import ALLOWED_FALL, raised_by

ARMS = ("random", "told", "learner", "forgetful", "copy")
COPY = 7000  # a copy is the same learner with other chance in its own choices, on the same island
_made: dict = {}


def tasks_of(seed: int) -> list:
    if seed not in _made:
        _made[seed] = far_tasks(seed)
    return _made[seed]


class FarRandom(Random):
    def act(self, senses):
        if senses["kiln"] and self.rng.random() < 0.2:
            return "smelt", self.rng.randrange(w.SLOTS)
        return super().act(senses)

    def attempt(self, things, target, left):
        return self.exam_rng.choice(list(operations(things, FAR_VERBS)))


class FarTold(Told):
    """The ceiling: the true laws as they stand, and it goes to the kiln and the bog. At the exam it plans with the laws
    after the turn, which is what the exam asks about."""

    verbs = FAR_VERBS

    def __init__(self, seed: int, laws):
        super().__init__(seed, laws)
        self.final = laws.after_the_turn()

    def _reach(self, senses, place, do):
        side = self.side(senses, place)
        return do(side) if side else self.towards(senses, place)

    def errand(self, senses):
        bag = senses["bag"]
        built = any(label[0] == "kiln" for label in self.map.values())
        step = None
        if not built:
            for slot, thing in enumerate(bag):
                if thing is not None and thing.shape == BOUND:
                    step = self._reach(senses, KILN, lambda side, s=slot: ("put", s, side))
                    break
        else:
            for slot, thing in enumerate(bag):
                law = thing is not None and self.laws.apply("smelt", thing)[2]
                if law and law not in self.done:
                    if senses["kiln"]:
                        self.done.add(law)
                        return "smelt", slot
                    step = self.towards(senses, KILN)
                    break
        if not step and "tan" not in self.done:
            if None in bag and self.map.get(BOG) == ("bog ready",):
                def fish(side):
                    self.done.add("tan")  # only when it does reach in
                    return "take", side

                step = self._reach(senses, BOG, fish)
            else:
                for slot, thing in enumerate(bag):
                    if thing is not None and self.laws.apply("steep", thing)[2] == "tan":
                        step = self._reach(senses, BOG, lambda side, s=slot: ("put", s, side))
                        break
        return step or super().errand(senses)

    def forecast(self, things, target):
        return 1.0 if plan(things, target, self.final.apply, 3, verbs=self.verbs) is not None else 0.0

    def attempt(self, things, target, left):
        found = plan(things, target, self.final.apply, min(left, 3), verbs=self.verbs)
        return found[0] if found else next(operations(things, self.verbs))


def make(arm: str, seed: int, island: FarIsland, learner: str):
    if arm == "random":
        return FarRandom(seed)
    if arm == "told":
        return FarTold(seed, island.laws)
    own = seed + COPY if arm == "copy" else seed
    goals = "chance" if arm == "aimless" else "own"
    return raised_by(learner)(own, memory=arm != "forgetful", noise_guard=True, goals=goals, rote=arm == "rote")


def old_tasks(agent, island: FarIsland, seed: int) -> float:
    set_, laws = tasks_of(seed + 10**6), island.laws.after_the_turn()
    return sum(t.solved_by(agent.attempt, laws) for t in set_) / len(set_)


def keeping(agent, island, seed, kept):
    """As on the first island: the kept copy comes back when old tasks fell."""
    now = old_tasks(agent, island, seed)
    if kept is not None:
        held = agent.keep()
        agent.restore(kept)
        before = old_tasks(agent, island, seed)
        if now < before - ALLOWED_FALL:
            return kept, True
        agent.restore(held)
    return agent.keep(), False


def exam(agent, island: FarIsland, seed: int) -> dict:
    set_, laws = tasks_of(seed), island.laws.after_the_turn()
    forecasts = [agent.forecast(tuple(t.things), t.target) for t in set_]
    passed = [t.solved_by(agent.attempt, laws) for t in set_]

    def share(part=None, depth=None):
        chosen = [p for t, p in zip(set_, passed, strict=True)
                  if (part is None or t.part == part) and (depth is None or t.depth == depth)]
        return round(sum(chosen) / len(chosen), 3) if chosen else None

    return {"all": share(), **{part: share(part) for part in PARTS}, "depth": [share(depth=d) for d in (1, 2, 3)],
            "ranking": ranking_score(forecasts, passed),
            "ranking_by_simplicity": ranking_score([-t.depth for t in set_], passed)}


def life(arm: str, seed: int, change: str | None = None, days: int = w.WEEK, learner: str = "first",
         ground: tuple | None = None) -> dict:
    """`ground` is (name, island, maker of agents, exam) of an island built on this one (`late_run.py`)."""
    started = time.monotonic()
    name, island_of, agent_of, exam_of = ground or ("far", FarIsland, make, exam)
    island = island_of(seed, change)
    agent = agent_of(arm, seed, island, learner)
    senses, exams, noticed = island.senses(), {}, None
    kept, undone = None, []
    noise_by_day = []  # steps spent by the noise stone: when in a long life the agent turns to it
    for step in range(1, days * w.DAY + 1):
        senses = island.step(agent.act(senses))
        if noticed is None and agent.changed:
            noticed = step
        if step % w.DAY == 0:
            day = step // w.DAY
            if arm in ("learner", "copy"):
                kept, went_back = keeping(agent, island, seed, kept)
                undone += [day] if went_back else []
            exams[day] = exam_of(agent, island, seed)
            noise_by_day.append(island.noise_steps - sum(noise_by_day))
    return {
        "island": name, "arm": arm, "seed": seed, "change": change, "exams": exams, "found": sorted(island.found),
        "found_at": island.found, "noise_share": round(island.noise_steps / (days * w.DAY), 4),
        "noise_by_day": noise_by_day,
        "owner_touches": island.touched, "collapses": island.collapses, "noticed_at": noticed,
        "changed_at": island.change_at if change else None, "undone_on_days": undone,
        "seconds": round(time.monotonic() - started, 1),
    }


__all__ = ["ARMS", "FarRandom", "FarTold", "exam", "life"]
