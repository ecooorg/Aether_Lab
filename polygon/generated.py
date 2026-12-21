"""Inexhaustible task supply (0.14.0): families built from an operation and a predicate.

Hand-written families run dry (Genesis solved all 46 solve tasks on 2026-12-20). Here a family is the product of one
operation over a list and one predicate on its items, so 6 x 6 = 36 families of four levels (144 levels) exist as
pure data. ``config/curriculum.json`` says how many of them are active; ``polygon.refill`` raises that number when a
participant has too few unsolved open tasks. Every reference is short and independent of the candidates, so the
level ladder rules of ``curriculum`` apply unchanged.
"""

from __future__ import annotations

import json
import random
from collections.abc import Callable
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "config" / "curriculum.json"
PARAMS = (2, 3, 5, 7)

Predicate = Callable[[int], bool]


def _predicates(m: int) -> dict[str, tuple[str, Predicate]]:
    return {
        "div": (f"divisible by {m}", lambda x: x % m == 0),
        "above": (f"greater than {m}", lambda x: x > m),
        "below": (f"smaller than -{m}", lambda x: x < -m),
        "rem1": (f"leaving remainder 1 when divided by {m}", lambda x: x % m == 1),
        "near": (f"with absolute value at most {m}", lambda x: abs(x) <= m),
        "evenq": (f"whose integer quotient by {m} (floor) is even", lambda x: (x // m) % 2 == 0),
    }


def _count(values: list[int], p: Predicate) -> int:
    return sum(1 for x in values if p(x))


def _longest(values: list[int], p: Predicate) -> int:
    best = run = 0
    for x in values:
        run = run + 1 if p(x) else 0
        best = max(best, run)
    return best


def _total(values: list[int], p: Predicate) -> int:
    return sum(x for x in values if p(x))


def _runs(values: list[int], p: Predicate) -> int:
    count, inside = 0, False
    for x in values:
        if p(x) and not inside:
            count += 1
        inside = p(x)
    return count


def _flips(values: list[int], p: Predicate) -> int:
    return sum(1 for a, b in zip(values, values[1:], strict=False) if p(a) != p(b))


def _first(values: list[int], p: Predicate) -> int:
    return next((i for i, x in enumerate(values) if p(x)), -1)


OPERATIONS: dict[str, tuple[str, Callable[[list[int], Predicate], int]]] = {
    "count": ("Number of items", _count),
    "longest": ("Length of the longest contiguous run of items", _longest),
    "total": ("Sum of the items", _total),
    "runs": ("Number of maximal contiguous runs of items", _runs),
    "flips": ("Number of adjacent pairs in which exactly one of the two values is among the items", _flips),
    "first": ("Index of the first item (-1 if there is none)", _first),
}


def catalogue() -> list[tuple[str, str, int]]:
    """(operation, predicate, index) for every generated family, in activation order."""
    names = list(_predicates(2))
    return [(op, pred, i) for i, (op, pred) in enumerate((o, p) for p in names for o in OPERATIONS)]


def family(op: str, pred: str) -> tuple:
    lead, function = OPERATIONS[op]

    def describe(m: int) -> str:
        return f"{lead} {_predicates(m)[pred][0]}."

    def make(m: int) -> Callable[[list[int]], object]:
        predicate = _predicates(m)[pred][1]
        return lambda values: function(values, predicate)

    def inputs(_param: int, level: int) -> Callable[[random.Random], list[int]]:
        longest = 10 + 14 * level
        return lambda rng: [rng.randint(-30, 30) for _ in range(rng.randint(0, longest))]

    return (f"gen_{op}_{pred}", describe, "int", make, PARAMS, inputs)


def active_count(path: Path = CONFIG) -> int:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return max(0, min(int(data["generated_families"]), len(catalogue())))
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def families(count: int | None = None) -> tuple:
    n = active_count() if count is None else count
    return tuple(family(op, pred) for op, pred, _ in catalogue()[:n])
