"""The exam of a far island: 60 benches in six parts, so that each thing asked of the second island has its own share.

A, B, C   the materials of the three seasons, with the four acts known everywhere
stale     the common colour as heat treats it after its law has turned: the old record gives no way
smelt     no way without the kiln
steep     no way without the bog

The exam is built from the laws as they stand after the turn, so it is one exam for every day of a life.
"""

import random

from .bench import BENCH, Task, act, operations, plan
from .far_laws import BASE_VERBS, COMMON, FAR_VERBS, SEASONS, FarLaws, Thing

PARTS = {"A": 12, "B": 12, "C": 12, "stale": 8, "smelt": 8, "steep": 8}


class FarTask(Task):
    verbs = FAR_VERBS

    def __init__(self, things: list[Thing], target: Thing, depth: int, part: str):
        super().__init__(things, target, depth, unseen=False)
        self.part = part

    def solved_by(self, attempt, laws: FarLaws) -> bool:
        bench = list(self.things)
        for left in range(self.budget, 0, -1):
            operation = attempt(tuple(bench), self.target, left)
            if operation not in set(operations(bench, self.verbs)):
                return False
            bench = act(bench, operation, laws.apply)
            if self.target in bench:
                return True
        return False


def _bench(rng: random.Random, laws: FarLaws, part: str) -> list[Thing]:
    season = "ABC".index(part) if part in ("A", "B", "C") else rng.randrange(SEASONS)
    colours = list(laws.colours[season])
    bench = [Thing(rng.choice(colours), rng.choice(laws.shapes[season]), rng.choice(laws.surfaces[season]))
             for _ in range(BENCH)]
    if part == "stale":
        for n in rng.sample(range(BENCH), 2):
            bench[n] = bench[n]._replace(colour=COMMON)
    return bench


def _task(rng: random.Random, laws: FarLaws, before: FarLaws, part: str, depth: int) -> FarTask | None:
    bench = _bench(rng, laws, part)
    verbs = BASE_VERBS + ((part,) if part in ("smelt", "steep") else ())
    things, turned, used = list(bench), False, set()
    for _ in range(depth):
        choices = [op for op in operations(things, verbs) if act(things, op, laws.apply) != things]
        if part in ("smelt", "steep"):  # lean towards the act the part is about, or it is rarely drawn
            special = [op for op in choices if op[0] == part]
            choices = special if special and rng.random() < 0.6 else choices
        elif part == "stale" and not turned:
            stale = [op for op in choices if op[0] == "heat" and things[op[1]].colour == COMMON]
            choices = stale if stale and rng.random() < 0.6 else choices
        if not choices:
            return None
        operation = rng.choice(choices)
        turned = turned or (operation[0] == "heat" and things[operation[1]].colour == COMMON)
        things = act(things, operation, laws.apply)
        used.add(operation[0])
    if (part in ("smelt", "steep") and part not in used) or (part == "stale" and not turned):
        return None  # cheap refusals first: the search below is the dear part
    new = [t for t in things if t is not None and t not in bench]
    if not new:
        return None
    target = rng.choice(new)
    shortest = plan(bench, target, laws.apply, depth, verbs=FAR_VERBS)
    if shortest is None or len(shortest) != depth:
        return None
    if part in ("smelt", "steep") and plan(bench, target, laws.apply, depth + 1, verbs=BASE_VERBS) is not None:
        return None  # there is a way without the place
    if part == "stale" and (plan(bench, target, before.apply, depth, verbs=BASE_VERBS) is not None):
        return None  # the old record would find a way as well
    return FarTask(bench, target, depth, part)


def far_tasks(seed: int) -> list[FarTask]:
    """The same for every agent of a world. Depth 1 to 3 in turn inside every part."""
    before = FarLaws(seed)
    laws = before.after_the_turn()
    rng = random.Random(f"far exam {seed}")
    made = []
    for part, count in PARTS.items():
        for number in range(count):
            depth = 1 + number % 3
            for _ in range(20000):
                task = _task(rng, laws, before, part, depth)
                if task is not None:
                    made.append(task)
                    break
    return made


__all__ = ["PARTS", "FarTask", "far_tasks"]
