"""Self-generated curriculum (audit 5 item E4, pulled forward by the owner on 2026-12-12).

A family ``g<seed>_0`` ... ``g<seed>_5`` is derived only from its seed: random typed DSL pipelines (one to three list
operations, then a reducer half of the time) over the base operations. A program is kept only when it runs without error on
probe inputs, is not constant and behaves differently from every hand-written task and from the earlier programs of the family.
The task's checker is the generating program run by the DSL interpreter; the learner sees examples only, never the program.
The same seed always gives the same family, so the trusted finalizer re-verifies generated skills exactly like named ones.
"""

from __future__ import annotations

import random
import re
from collections.abc import Callable

from ace.program_learning.dsl.interpreter import run_text
from ace.program_learning.dsl.ops import DslError

from . import Task

FAMILY_SIZE = 6
MAX_SEED = 2000
NAME = re.compile(r"^g([1-9][0-9]{0,3})_([0-9])$")
LIST_OPS: tuple[tuple[str, str | None, tuple[int, ...]], ...] = (
    ("sort", None, ()), ("reverse", None, ()), ("unique", None, ()), ("take", "nat", (1, 2, 3)), ("drop", "nat", (1, 2)),
    ("filter_gt", "int", (-1, 0, 2)), ("filter_lt", "int", (0, 1, 3)), ("filter_even", None, ()), ("filter_odd", None, ()),
    ("map_add", "int", (-2, 1, 3)), ("map_mul", "int", (-1, 2, 3)), ("map_mod", "pos", (2, 3, 4)), ("map_abs", None, ()),
    ("map_neg", None, ()),
)
REDUCERS = ("sum", "len", "max", "min", "head", "last")
_PROBE_RNG = random.Random(20261212)
PROBES: tuple[tuple[int, ...], ...] = ((), (0,), (5, -5, 5), (3, 1, 3, 2, 1, 1, 4)) + tuple(
    tuple(_PROBE_RNG.randint(-9, 9) for _ in range(_PROBE_RNG.randint(0, 12))) for _ in range(120))


def _program(rng: random.Random) -> tuple[str, int]:
    depth = rng.randint(1, 3)
    text = "x"
    for _ in range(depth):
        name, kind, values = rng.choice(LIST_OPS)
        text = f"({name}{':' + str(rng.choice(values)) if kind else ''} {text})"
    if rng.random() < 0.5:
        text = f"({rng.choice(REDUCERS)} {text})"
        depth += 1
    return text, depth


def _signature(text: str) -> tuple | None:
    try:
        outputs = [run_text(text, list(probe)) for probe in PROBES]
    except DslError:
        return None
    frozen = tuple(tuple(v) if isinstance(v, list) else v for v in outputs)
    if len(set(frozen)) < 3 or all(out == probe for out, probe in zip(frozen, PROBES)):
        return None  # (almost) constant, or the identity
    return frozen


def _known_signatures() -> set[tuple]:
    from . import BASE_BY_NAME

    known = set()
    for task in BASE_BY_NAME.values():
        try:
            outputs = [task.check(list(probe)) for probe in PROBES]
        except Exception:  # a hand-written checker that rejects a probe cannot collide with a generated task
            continue
        known.add(tuple(tuple(v) if isinstance(v, list) else v for v in outputs))
    return known


def _checker(text: str) -> Callable[[list[int]], int | list[int]]:
    return lambda xs: run_text(text, list(xs))


_CACHE: dict[int, tuple[list[Task], set[tuple]]] = {}


def _build(seed: int) -> tuple[list[Task], set[tuple]]:
    """Family ``seed`` and every signature used up to it: a behaviour already given to an earlier family is not repeated."""
    if seed in _CACHE:
        return _CACHE[seed]
    seen = set(_build(seed - 1)[1]) if seed > 1 else _known_signatures()
    rng = random.Random(f"ace-curriculum-{seed}")
    tasks: list[Task] = []
    while len(tasks) < FAMILY_SIZE:
        text, depth = _program(rng)
        signature = _signature(text)
        if signature is None or signature in seen:
            continue
        seen.add(signature)
        out_type = "list" if isinstance(signature[-1], tuple) else "int"
        tasks.append(Task(f"g{seed}_{len(tasks)}", f"gen_d{depth}", f"Generated curriculum task (seed {seed}, depth {depth}).",
                          out_type, _checker(text)))
    _CACHE[seed] = (tasks, seen)
    return _CACHE[seed]


def family(seed: int) -> list[Task]:
    if not isinstance(seed, int) or isinstance(seed, bool) or not 1 <= seed <= MAX_SEED:
        raise ValueError("curriculum seed out of range")
    for earlier in range(1, seed):  # iterative warm-up keeps the recursion shallow
        _build(earlier)
    return list(_build(seed)[0])


def lookup(name: str) -> Task | None:
    match = NAME.match(name) if isinstance(name, str) else None
    if not match:
        return None
    seed, index = int(match.group(1)), int(match.group(2))
    if index >= FAMILY_SIZE:
        return None
    return family(seed)[index]
