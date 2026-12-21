"""Deterministic train / validation / holdout splits with a leakage check."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass

MAX_LEN = 12
VALUE_RANGE = (-9, 9)

EDGE_CASES: tuple[tuple[int, ...], ...] = (
    (), (0,), (5,), (-3,), (2, 2, 2), (1, 2, 3, 4, 5), (5, 4, 3, 2, 1), (-1, -2, -3), (0, 0, 1),
    (9, -9), (3, 3, 4, 4, 5), (7, 1, 7, 1, 7, 1), (2, 4, 6, 8), (1, 3, 5, 7, 9),
)


def _digest(values: list[int]) -> str:
    return hashlib.sha256(repr(tuple(values)).encode()).hexdigest()[:16]


def _draw(rng: random.Random) -> list[int]:
    length = rng.randint(0, MAX_LEN)
    return [rng.randint(*VALUE_RANGE) for _ in range(length)]


def draw_inputs(task_name: str, split: str, seed: int, count: int, exclude: frozenset[str] = frozenset()) -> list[list[int]]:
    """``count`` distinct inputs for one split; a string seed keeps every split reproducible and independent."""
    rng = random.Random(f"ace:{task_name}:{split}:{seed}")
    seen = set(exclude)
    result: list[list[int]] = []
    attempts = 0
    while len(result) < count and attempts < count * 200:
        attempts += 1
        candidate = _draw(rng)
        key = _digest(candidate)
        if key in seen:
            continue
        seen.add(key)
        result.append(candidate)
    return result


@dataclass(frozen=True)
class Splits:
    train: tuple[tuple[int, ...], ...]
    validation: tuple[tuple[int, ...], ...]
    holdout: tuple[tuple[int, ...], ...]

    def digests(self, part: str) -> frozenset[str]:
        return frozenset(_digest(list(item)) for item in getattr(self, part))


def make_splits(task_name: str, seed: int, train: int = 40, validation: int = 200, holdout: int = 100) -> Splits:
    """Holdout inputs never appear in train or validation (checked by digest)."""
    train_inputs = draw_inputs(task_name, "train", seed, train)
    seen = frozenset(_digest(item) for item in train_inputs)
    validation_inputs = draw_inputs(task_name, "validation", seed, validation, seen)
    seen = seen | frozenset(_digest(item) for item in validation_inputs)
    holdout_inputs = draw_inputs(task_name, "holdout", seed, holdout, seen)
    return Splits(tuple(map(tuple, train_inputs)), tuple(map(tuple, validation_inputs)), tuple(map(tuple, holdout_inputs)))
