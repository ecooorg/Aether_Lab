"""The reference interpreter: follows the definition word by word and is slow on purpose.

``engine`` is the fast one; the two were written separately and must agree on every program.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from world.language.reader import Program, expand, size

LARGEST = 10**12
MOST_LOOP_STEPS = 10_000


@dataclass(frozen=True)
class Failure:
    reason: str  # too_big, too_long, no_term or zero_division


Value = int | Failure


@dataclass(frozen=True)
class Outcome:
    values: tuple[Value, ...]
    steps: int

    def first_wrong(self, terms: Sequence[int]) -> int | None:
        for place, (made, true) in enumerate(zip(self.values, terms, strict=True)):
            if made != true:
                return place
        return None


def _limit(value: int) -> Value:
    return value if abs(value) <= LARGEST else Failure("too_big")


def _apply(name: str, x: Value, y: Value) -> Value:
    if isinstance(x, Failure):
        return x
    if isinstance(y, Failure):
        return y
    if name in ("div", "mod") and y == 0:
        return Failure("zero_division")
    if name == "add":
        return _limit(x + y)
    if name == "sub":
        return _limit(x - y)
    if name == "mul":
        return _limit(x * y)
    return x // y if name == "div" else x % y


def _operations(program: Program) -> int:
    if not isinstance(program, tuple):
        return 0
    return 1 + sum(_operations(part) for part in program[1:])


def evaluate(program: Program, count: int, terms: Sequence[int] = (), pieces: dict | None = None) -> Outcome:
    """Values at positions 0 to ``count - 1``.

    ``terms`` are the known terms. Beyond them an earlier term is the program's own result.
    """
    program = expand(program, pieces)
    steps = 0
    own: list[Value] = []

    def term(place: int) -> Value:
        if place < 0:
            return Failure("no_term")
        return terms[place] if place < len(terms) else own[place]

    def body(part: Program, n: int, s: int, i: int) -> Value:
        nonlocal steps
        if not isinstance(part, tuple):
            return {"n": n, "s": s, "i": i}[part] if isinstance(part, str) else part
        values = [body(x, n, s, i) for x in part[1:]]
        steps += 1
        if part[0] == "if":
            return values[0] if isinstance(values[0], Failure) else values[1] if values[0] > 0 else values[2]
        return _apply(part[0], *values)

    def loop(part: Program, rounds: Value, start: Value, n: int) -> Value:
        if isinstance(rounds, Failure):
            return rounds
        if isinstance(start, Failure):
            return start
        if rounds * (_operations(part) + 1) > MOST_LOOP_STEPS:
            return Failure("too_long")
        state: Value = start
        for i in range(1, rounds + 1):
            state = body(part, n, state, i)
            if isinstance(state, Failure):
                break
        return state

    totals: dict[tuple[int, ...], Value] = {}

    def at(part: Program, n: int, path: tuple[int, ...]) -> Value:
        """The value of one part at position ``n``; every part is computed at every position."""
        nonlocal steps
        if isinstance(part, int):
            return part
        if part == "n":
            return n
        name = part[0]
        if name == "a":
            steps += 1
            return term(n - part[1])
        if name == "first":
            steps += 1
            return terms[part[1]] if part[1] < len(terms) else Failure("no_term")
        if name == "loop":
            rounds, start = at(part[2], n, (*path, 2)), at(part[3], n, (*path, 3))
            steps += 1
            return loop(part[1], rounds, start, n)
        values = [at(x, n, (*path, k)) for k, x in enumerate(part[1:], start=1)]
        steps += 1
        if name == "if":
            return values[0] if isinstance(values[0], Failure) else values[1] if values[0] > 0 else values[2]
        if name in ("sum", "prod"):
            before = totals.get(path, 0 if name == "sum" else 1)
            totals[path] = _apply("add" if name == "sum" else "mul", before, values[0])
            return totals[path]
        return _apply(name, *values)

    for n in range(count):
        own.append(at(program, n, ()))
    return Outcome(tuple(own), steps)


def cost(program: Program, outcome: Outcome) -> float:
    """Size plus the logarithm of the average steps per position."""
    return size(program) + math.log2(1 + outcome.steps / max(1, len(outcome.values)))
