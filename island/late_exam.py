"""The part `late` of the exam: 12 benches with no way that leaves out burying.

Four things of a bench share colour and shape and differ in the surface, so that naming the act is not enough: which
surface ripens into which has to be known. No slip is forgiven: a guess among
the four is right about one time in four.
"""

import random

from .bench import act, operations, plan
from .far_exam import FarTask
from .far_laws import SEASONS
from .late_laws import LATE_VERBS, RIPE, LateLaws, Thing

LATE_TASKS = 12  # of depth 1 and 2 in turn
LIMIT = 20_000  # benches a search may look at: every chain of two acts, with eight acts known


class LateTask(FarTask):
    verbs = LATE_VERBS

    @property
    def budget(self) -> int:
        return self.depth  # no slip is forgiven: with one, ripening at random solves too much


def _task(rng: random.Random, laws: LateLaws, depth: int) -> LateTask | None:
    season = rng.randrange(SEASONS)
    colours, shapes, surfaces = laws.colours[season], laws.shapes[season], laws.surfaces[season]
    colour, shape = rng.choice(colours), rng.choice(shapes)
    bench = [Thing(colour, shape, surface) for surface in surfaces]
    bench.append(Thing(rng.choice(colours), rng.choice(shapes), rng.choice(surfaces)))
    rng.shuffle(bench)
    alike = {n for n, t in enumerate(bench) if (t.colour, t.shape) == (colour, shape)}
    things, used = list(bench), set()
    for _ in range(depth):
        choices = [op for op in operations(things, LATE_VERBS) if act(things, op, laws.apply) != things
                   and (op[0] != "ripen" or op[1] in alike)]  # the fifth thing alone would be no question
        special = [op for op in choices if op[0] == "ripen"]
        choices = special if special and "ripen" not in used and rng.random() < 0.6 else choices
        if not choices:
            return None
        operation = rng.choice(choices)
        things = act(things, operation, laws.apply)
        used.add(operation[0])
    # only the pit makes a ripe surface, so such a target has no way without it
    new = [t for t in things if t is not None and t not in bench and t.surface in RIPE]
    if "ripen" not in used or not new:
        return None
    target = rng.choice(new)
    shortest = plan(bench, target, laws.apply, depth, limit=LIMIT, verbs=LATE_VERBS)
    if shortest is None or len(shortest) != depth:
        return None
    return LateTask(bench, target, depth, "late")


def late_tasks(seed: int) -> list[LateTask]:
    laws = LateLaws(seed).after_the_turn()
    rng = random.Random(f"late exam {seed}")
    made = []
    for number in range(LATE_TASKS):
        for _ in range(20000):
            task = _task(rng, laws, 1 + number % 2)
            if task is not None:
                made.append(task)
                break
    return made


__all__ = ["LATE_TASKS", "LateTask", "late_tasks"]
