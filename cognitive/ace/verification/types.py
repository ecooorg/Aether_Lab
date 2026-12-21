"""Runtime type checks for values crossing the skill boundary."""

from __future__ import annotations

from typing import Any

from ace.program_learning.dsl import INT, LIST, MAX_ABS_VALUE


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and abs(value) <= MAX_ABS_VALUE


def is_int_list(value: Any) -> bool:
    return isinstance(value, (list, tuple)) and all(is_int(item) for item in value)


def value_matches(kind: str, value: Any) -> bool:
    if kind == INT:
        return is_int(value)
    if kind == LIST:
        return is_int_list(value)
    return False
