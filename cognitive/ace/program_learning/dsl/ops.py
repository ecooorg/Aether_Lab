"""Operation table of the ACE DSL: names, types and pure deterministic implementations.

Values are plain ``int`` or ``tuple[int, ...]`` (immutable lists). Every operation is total on well-typed
input except where it raises ``EvalError`` (integer range) so that candidates can be pruned. There is no
operation that reaches the file system, the network, the clock or randomness.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

INT = "int"
LIST = "list"
MAX_ABS = 10**9
MAX_LIST = 512
PARAM_RANGES = {"nat": (0, 9), "pos": (1, 9), "int": (-9, 9)}


class DslError(Exception):
    """Base class of every DSL failure."""


class TypeCheckError(DslError):
    pass


class EvalError(DslError):
    pass


class ResourceError(DslError):
    pass


@dataclass(frozen=True)
class OpSpec:
    name: str
    arg_types: tuple[str, ...]
    result: str
    param: str | None
    fn: Callable[..., object]


def _int(value: int) -> int:
    if abs(value) > MAX_ABS:
        raise EvalError("integer out of range")
    return value


def _list(values: tuple[int, ...]) -> tuple[int, ...]:
    if len(values) > MAX_LIST:
        raise EvalError("list too long")
    for item in values:
        _int(item)
    return values


def _spec(name: str, args: tuple[str, ...], result: str, param: str | None, fn: Callable[..., object]) -> OpSpec:
    return OpSpec(name, args, result, param, fn)


_OPS = [
    _spec("sort", (LIST,), LIST, None, lambda _p, xs: tuple(sorted(xs))),
    _spec("reverse", (LIST,), LIST, None, lambda _p, xs: tuple(reversed(xs))),
    _spec("unique", (LIST,), LIST, None, lambda _p, xs: tuple(dict.fromkeys(xs))),
    _spec("take", (LIST,), LIST, "nat", lambda p, xs: xs[:p]),
    _spec("drop", (LIST,), LIST, "nat", lambda p, xs: xs[p:]),
    _spec("filter_gt", (LIST,), LIST, "int", lambda p, xs: tuple(v for v in xs if v > p)),
    _spec("filter_lt", (LIST,), LIST, "int", lambda p, xs: tuple(v for v in xs if v < p)),
    _spec("filter_eq", (LIST,), LIST, "int", lambda p, xs: tuple(v for v in xs if v == p)),
    _spec("filter_even", (LIST,), LIST, None, lambda _p, xs: tuple(v for v in xs if v % 2 == 0)),
    _spec("filter_odd", (LIST,), LIST, None, lambda _p, xs: tuple(v for v in xs if v % 2 == 1)),
    _spec("map_add", (LIST,), LIST, "int", lambda p, xs: _list(tuple(v + p for v in xs))),
    _spec("map_mul", (LIST,), LIST, "int", lambda p, xs: _list(tuple(v * p for v in xs))),
    _spec("map_mod", (LIST,), LIST, "pos", lambda p, xs: tuple(v % p for v in xs)),
    _spec("map_abs", (LIST,), LIST, None, lambda _p, xs: tuple(abs(v) for v in xs)),
    _spec("map_neg", (LIST,), LIST, None, lambda _p, xs: tuple(-v for v in xs)),
    _spec("concat", (LIST, LIST), LIST, None, lambda _p, a, b: _list(a + b)),
    _spec("sum", (LIST,), INT, None, lambda _p, xs: _int(sum(xs))),
    _spec("len", (LIST,), INT, None, lambda _p, xs: len(xs)),
    _spec("max", (LIST,), INT, None, lambda _p, xs: max(xs) if xs else 0),
    _spec("min", (LIST,), INT, None, lambda _p, xs: min(xs) if xs else 0),
    _spec("head", (LIST,), INT, None, lambda _p, xs: xs[0] if xs else 0),
    _spec("last", (LIST,), INT, None, lambda _p, xs: xs[-1] if xs else 0),
    _spec("add", (INT, INT), INT, None, lambda _p, a, b: _int(a + b)),
    _spec("sub", (INT, INT), INT, None, lambda _p, a, b: _int(a - b)),
    _spec("add_k", (INT,), INT, "int", lambda p, a: _int(a + p)),
    _spec("mul_k", (INT,), INT, "int", lambda p, a: _int(a * p)),
]

OPS: dict[str, OpSpec] = {spec.name: spec for spec in _OPS}
OP_ORDER: tuple[str, ...] = tuple(spec.name for spec in _OPS)


def param_values(kind: str, candidates: tuple[int, ...]) -> tuple[int, ...]:
    """Parameter values of one kind that fall inside its legal range, in a fixed order."""
    low, high = PARAM_RANGES[kind]
    return tuple(value for value in candidates if low <= value <= high)


def param_ok(kind: str | None, value: int | None) -> bool:
    if kind is None:
        return value is None
    if value is None or isinstance(value, bool):
        return False
    low, high = PARAM_RANGES[kind]
    return low <= value <= high
