"""The outside exam: a bench of things and a few operations to make a named thing with them.

The exam is built from the laws of the world, the agent sees only the bench and the target.
`familiar` benches use colour and shape pairs that lie on the island, `unseen` ones use the pairs it holds back.
"""

import random

from .physics import TWO_HANDED, VERBS, Laws, Thing, random_thing

BENCH = 5


def operations(things, verbs=VERBS):
    for verb in verbs:
        if verb in TWO_HANDED:
            for i in range(len(things)):
                for j in range(len(things)):
                    if i != j and things[i] is not None and things[j] is not None:
                        yield verb, i, j
        else:
            for i in range(len(things)):
                if things[i] is not None:
                    yield verb, i


def act(things: list, operation: tuple, apply) -> list:
    """The bench after `operation`, as `apply` (the true laws or a model of them) says."""
    after = list(things)
    if len(operation) == 2:  # written out for one and two things: the exam search comes here millions of times
        verb, one = operation
        after[one] = apply(verb, things[one])[0]
    else:
        verb, one, two = operation
        after[one], after[two] = apply(verb, things[one], things[two])[:2]
    return after


def plan(things, target: Thing, apply, depth: int, limit: int = 4000, verbs=VERBS):
    """Shortest list of operations that `apply` says ends with `target` on the bench, or None."""
    if target in things:
        return []
    frontier, seen = [(list(things), [])], {tuple(things)}
    for _ in range(depth):
        following = []
        for bench, done in frontier:
            for operation in operations(bench, verbs):
                after = act(bench, operation, apply)
                key = tuple(after)
                if key in seen:
                    continue
                if target in after:
                    return done + [operation]
                seen.add(key)
                following.append((after, done + [operation]))
                if len(seen) >= limit:
                    return None
        frontier = following
    return None


class Task:
    def __init__(self, things: list[Thing], target: Thing, depth: int, unseen: bool):
        self.things, self.target, self.depth, self.unseen = things, target, depth, unseen

    @property
    def budget(self) -> int:
        return self.depth + 1  # operations allowed: one slip is forgiven

    def solved_by(self, attempt, laws: Laws) -> bool:
        """`attempt(bench, target, left)` names the next operation; the world alone says what comes of it."""
        bench = list(self.things)
        for left in range(self.budget, 0, -1):
            operation = attempt(tuple(bench), self.target, left)
            if operation not in set(operations(bench)):
                return False
            bench = act(bench, operation, laws.apply)
            if self.target in bench:
                return True
        return False


def tasks(laws: Laws, seed: int, held: set[tuple[int, int]], count: int = 60) -> list[Task]:
    """`count` tasks of depth 1 to 3, half familiar and half unseen, the same for every agent of a world."""
    rng = random.Random(f"exam {seed}")
    made = []
    for number in range(count):
        unseen, depth = number % 2 == 1, 1 + (number // 2) % 3
        for _ in range(2000):
            bench = []
            while len(bench) < BENCH:
                thing = random_thing(rng, range(5), range(4))
                if ((thing.colour, thing.shape) in held) == unseen:
                    bench.append(thing)
            things, chain = list(bench), 0
            while chain < depth:
                choices = [op for op in operations(things) if act(things, op, laws.apply) != things]
                if not choices:
                    break
                operation = rng.choice(choices)
                things, chain = act(things, operation, laws.apply), chain + 1
            new = [t for t in things if t is not None and t not in bench]
            if chain < depth or not new:
                continue
            target = rng.choice(new)
            shortest = plan(bench, target, laws.apply, depth)
            if shortest is not None and len(shortest) == depth:
                made.append(Task(bench, target, depth, unseen))
                break
    return made


def ranking_score(forecasts: list[float], passed: list[bool]) -> float | None:
    """Chance that a passed task was ranked above a failed one (0.5 is a coin); None when all passed or all failed."""
    good = [f for f, p in zip(forecasts, passed, strict=True) if p]
    bad = [f for f, p in zip(forecasts, passed, strict=True) if not p]
    if not good or not bad:
        return None
    return sum((g > b) + 0.5 * (g == b) for g in good for b in bad) / (len(good) * len(bad))


__all__ = ["BENCH", "Task", "act", "operations", "plan", "ranking_score", "tasks"]
