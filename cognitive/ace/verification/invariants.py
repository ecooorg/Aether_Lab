"""Named postconditions checked on (input, output) pairs. A violation is a counterexample."""

from __future__ import annotations

from collections.abc import Callable, Sequence

Invariant = Callable[[Sequence[int], int | Sequence[int]], bool]


def _seq(value: int | Sequence[int]) -> Sequence[int] | None:
    return None if isinstance(value, int) else value


def _sorted_ascending(_x: Sequence[int], y: int | Sequence[int]) -> bool:
    s = _seq(y)
    return s is not None and all(a <= b for a, b in zip(s, s[1:]))


def _sorted_descending(_x: Sequence[int], y: int | Sequence[int]) -> bool:
    s = _seq(y)
    return s is not None and all(a >= b for a, b in zip(s, s[1:]))


def _no_duplicates(_x: Sequence[int], y: int | Sequence[int]) -> bool:
    s = _seq(y)
    return s is not None and len(set(s)) == len(s)


def _subset_of_input(x: Sequence[int], y: int | Sequence[int]) -> bool:
    s = _seq(y)
    return s is not None and set(s) <= set(x)


def _sublist_of_input(x: Sequence[int], y: int | Sequence[int]) -> bool:
    s = _seq(y)
    if s is None:
        return False
    pool = list(x)
    for item in s:
        if item not in pool:
            return False
        pool.remove(item)
    return True


def _length_at_most_3(_x: Sequence[int], y: int | Sequence[int]) -> bool:
    s = _seq(y)
    return s is not None and len(s) <= 3


INVARIANTS: dict[str, Invariant] = {
    "sorted_ascending": _sorted_ascending,
    "sorted_descending": _sorted_descending,
    "no_duplicates": _no_duplicates,
    "subset_of_input": _subset_of_input,
    "sublist_of_input": _sublist_of_input,
    "length_at_most_3": _length_at_most_3,
}


def violated(names: Sequence[str], x: Sequence[int], y: int | Sequence[int]) -> list[str]:
    """Names of the postconditions that do not hold; an unknown name counts as violated (fail closed)."""
    return [name for name in names if name not in INVARIANTS or not INVARIANTS[name](x, y)]
