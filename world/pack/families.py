"""Families: groups of sequences that look alike by simple signs of their shown terms."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence

SMALLEST = 200
Signs = tuple[str, ...]


def growth(terms: Sequence[int]) -> str:
    size = [abs(x) for x in terms]
    half = len(size) // 2
    if len(set(terms)) == 1:
        return "constant"
    if max(size) <= 2:
        return "tiny"
    early, late = max(size[:half]), max(size[half:])
    if late <= max(early, 9):
        return "bounded"
    if late <= 4 * len(terms):
        return "slow"
    return "power" if late <= 32 * max(early, 1) else "fast"


def periodic(values: Sequence[int], longest: int = 4) -> bool:
    return any(
        all(values[k] == values[k - period] for k in range(period, len(values))) for period in range(1, longest + 1)
    )


def simplifies(terms: Sequence[int]) -> bool:
    """Whether repeated differences end in a constant within three rounds."""
    row = list(terms)
    for _ in range(4):
        if len(set(row)) == 1:
            return True
        row = [b - a for a, b in zip(row, row[1:], strict=False)]
    return False


def signs(terms: Sequence[int]) -> Signs:
    rising = all(a <= b for a, b in zip(terms, terms[1:], strict=False))
    return (
        growth(terms),
        "mixed" if min(terms) < 0 else "plus",
        "rising" if rising else "jumping",
        "repeats" if len(set(terms)) < len(terms) else "distinct",
        "even" if periodic([x % 2 for x in terms]) else "uneven",
        "thirds" if periodic([x % 3 for x in terms]) else "unthirds",
        "simplifies" if simplifies(terms) else "stays",
    )


def arrange(practice: Iterable[Signs]) -> dict[str, str]:
    """Combination of signs to family name; small groups join the most similar large one."""
    count = Counter(practice)
    large = sorted((s for s, n in count.items() if n >= SMALLEST), key=lambda s: (-count[s], s))
    if not large:
        raise ValueError("no family is large enough")
    names = {s: f"f{k:02d}" for k, s in enumerate(large, start=1)}
    return {"/".join(s): names[nearest(s, large)] for s in sorted(count)}


def nearest(one: Signs, large: Sequence[Signs]) -> Signs:
    """The most similar family; growth weighs double, and the larger family wins a tie."""

    def distance(other: Signs) -> tuple[int, int]:
        return sum(a != b for a, b in zip(one, other, strict=True)) + (one[0] != other[0]), large.index(other)

    return min(large, key=distance)


def family(terms: Sequence[int], table: dict[str, str]) -> str:
    mine = signs(terms)
    name = table.get("/".join(mine))
    if name is None:  # a combination never seen in practice
        known = sorted(table)
        name = table[min(known, key=lambda k: (sum(a != b for a, b in zip(mine, k.split("/"), strict=True)), k))]
    return name
