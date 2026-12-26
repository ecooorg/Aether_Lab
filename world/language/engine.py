"""Fast interpreter and shared table (``engine.c``), compiled on first use.

The compiled library lies in a cache folder named after the source text, never in the repository.
"""

from __future__ import annotations

import ctypes
import functools
import hashlib
import os
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from world.language.reader import Program, expand
from world.language.reference import Failure, Outcome

SOURCE = Path(__file__).with_name("engine.c")
OPERATIONS = (
    ("const", "n", "s", "i", "a", "first", "add", "sub", "mul", "div", "mod", "if", "sum", "prod", "loop")
)
CODE = {name: number for number, name in enumerate(OPERATIONS)}
LOWEST = -(2**63)
REASONS = {LOWEST + 1: "too_big", LOWEST + 2: "too_long", LOWEST + 3: "no_term", LOWEST + 4: "zero_division"}
FAILURES = {number: Failure(reason) for number, reason in REASONS.items()}
Int64 = ctypes.POINTER(ctypes.c_int64)
Int32 = ctypes.POINTER(ctypes.c_int32)


class _Settings(ctypes.Structure):
    _fields_ = [
        *((name, ctypes.c_int) for name in (
            "positions", "most", "shown", "sequences", "per_sequence", "most_cost", "body_cost", "body_room")),
        ("budget", ctypes.c_int64),
        ("terms", Int64),
        ("price", Int32),
        ("edge", Int32),
    ]


@functools.cache
def library() -> ctypes.CDLL:
    text = SOURCE.read_bytes()
    folder = Path(os.environ.get("AETHER_ENGINE_CACHE") or Path(tempfile.gettempdir()) / f"aether-engine-{os.getuid()}")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = folder / f"engine-{hashlib.sha256(text).hexdigest()[:16]}.so"
    if not target.is_file():
        made = target.with_suffix(f".{os.getpid()}")
        subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(made), str(SOURCE)], check=True)
        made.replace(target)
    lib = ctypes.CDLL(str(target))
    lib.evaluate.argtypes = [Int32, ctypes.c_int, ctypes.c_int, Int64, ctypes.c_int, Int64]
    lib.evaluate.restype = ctypes.c_int64
    lib.table_build.argtypes = [ctypes.POINTER(_Settings)]
    lib.table_build.restype = ctypes.c_void_p
    for name, kind in (("facts", Int64), ("hits", Int32), ("reach", Int32)):
        getattr(lib, f"table_{name}").argtypes = [ctypes.c_void_p, kind]
    for name, kind in (("entry", Int32), ("body", Int32), ("values", Int64)):
        getattr(lib, f"table_{name}").argtypes = [ctypes.c_void_p, ctypes.c_int, kind]
    lib.table_free.argtypes = [ctypes.c_void_p]
    lib.recurrences.argtypes = [
        Int64, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int64, ctypes.c_int, ctypes.c_int64, Int64,
        ctypes.c_int, Int64,
    ]
    lib.recurrences.restype = ctypes.c_int
    return lib


def encode(program: Program) -> list[int]:
    """Postfix numbers for the engine; the program must have its pieces written out."""
    if isinstance(program, int):
        return [CODE["const"], program]
    if isinstance(program, str):
        return [CODE[program], 0]
    name, parts = program[0], program[1:]
    if name in ("a", "first"):
        return [CODE[name], parts[0]]
    if name == "loop":
        body = encode(parts[0])
        operations = sum(code >= CODE["add"] for code in body[::2])
        return [*encode(parts[1]), *encode(parts[2]), CODE["loop"], len(body), operations, 0, *body]
    return [number for part in parts for number in encode(part)] + [CODE[name], 0]


def evaluate(program: Program, count: int, terms: Sequence[int] = (), pieces: dict | None = None) -> Outcome:
    """The same as ``reference.evaluate``, much faster."""
    code = encode(expand(program, pieces))
    out = (ctypes.c_int64 * count)()
    known = (ctypes.c_int64 * max(1, len(terms)))(*terms)
    steps = library().evaluate((ctypes.c_int32 * len(code))(*code), len(code), count, known, len(terms), out)
    if steps < 0:
        raise ValueError("program needs too deep a stack")
    return Outcome(tuple(FAILURES.get(value, value) for value in out), steps)


@functools.cache
def _numbers(most: int = 400, largest_size: int = 15) -> dict[int, Program]:
    """The shortest way to write small whole numbers with 0, 1 and 2."""
    best: dict[int, Program] = {}
    by_size: dict[int, list[int]] = {1: [0, 1, 2]}
    best.update({value: value for value in (0, 1, 2)})
    for size in range(3, largest_size + 1, 2):
        by_size[size] = []
        for left in range(1, size - 1, 2):
            for a in by_size[left]:
                for b in by_size[size - 1 - left]:
                    for name, value in (("add", a + b), ("mul", a * b), ("sub", a - b)):
                        if value not in best and abs(value) <= most:
                            best[value] = (name, best[a], best[b])
                            by_size[size].append(value)
    return best


def number(value: int) -> Program | None:
    """A program for a constant, or None when it would be long."""
    return _numbers().get(value)


def recurrence(p: int, q: int, r: int, s: int, first: int) -> Program | None:
    """``a(n) = p a(n-1) + q a(n-2) + r n + s`` as a program that starts with the shown terms."""
    total: Program | None = None
    for factor, value in ((p, ("a", 1)), (q, ("a", 2)), (r, "n"), (s, 1)):
        if factor == 0:
            continue
        size = number(abs(factor))
        if size is None:
            return None
        part = size if value == 1 else value if abs(factor) == 1 else ("mul", size, value)
        if total is None:
            total = part if factor > 0 else ("sub", 0, part)
        else:
            total = ("add" if factor > 0 else "sub", total, part)
    rule = 0 if total is None else total
    if first == 2:
        rule = ("if", ("sub", "n", 1), rule, ("first", 1))
    return ("if", "n", rule, ("first", 0))


def recurrences(
    starts: Sequence[Sequence[int]], *, budget: int, reach: int = 6, most_rest: int = 400, per_sequence: int = 4
) -> tuple[list[list[Program]], int]:
    """Short linear recurrences that fit each start, simplest first, and the steps used."""
    if not starts:
        return [], 0
    shown, room = len(starts[0]), per_sequence * len(starts)
    terms = (ctypes.c_int64 * (shown * len(starts)))(*(x for start in starts for x in start))
    out, steps = (ctypes.c_int64 * (6 * room))(), (ctypes.c_int64 * 1)()
    rows = library().recurrences(
        terms, len(starts), shown, reach, most_rest, per_sequence, budget, out, room, steps)
    found: list[list[Program]] = [[] for _ in starts]
    for k in range(rows):
        sequence, *rule = out[6 * k : 6 * k + 6]
        program = recurrence(*rule)
        if program is not None:
            found[sequence].append(program)
    return found, steps[0]


def even_prices() -> list[int]:
    return [1] * len(OPERATIONS)


class Table:
    """All short programs without earlier terms, cheapest first, equal results kept once.

    ``starts`` are the shown terms of sequences. ``hits[k]`` lists the entries that begin
    like ``starts[k]``, cheapest first. ``reach[k]`` is how many first terms some entry has in common with it, counted
    in steps of a quarter from one half of the start upwards.
    """

    def __init__(
        self,
        starts: Sequence[Sequence[int]] = (),
        *,
        budget: int,
        most: int = 1_000_000,
        positions: int = 24,
        per_sequence: int = 8,
        most_cost: int = 60,
        body_cost: int = 5,
        price: Sequence[int] | None = None,
        edge: Sequence[int] | None = None,
    ) -> None:
        shown = len(starts[0]) if starts else 0
        if any(len(start) != shown for start in starts):
            raise ValueError("all sequences must show the same number of terms")
        many = len(OPERATIONS)
        self._terms = (ctypes.c_int64 * max(1, shown * len(starts)))(*(x for start in starts for x in start))
        self._price = (ctypes.c_int32 * many)(*(price or even_prices()))
        self._edge = (ctypes.c_int32 * (3 * many * many))(*(edge or ()))
        settings = _Settings(
            positions, most, shown, len(starts), per_sequence, most_cost, body_cost, 4000, budget,
            self._terms, self._price, self._edge,
        )
        self.positions = positions
        self._lib = library()
        self._table = self._lib.table_build(ctypes.byref(settings))
        facts = (ctypes.c_int64 * 5)()
        self._lib.table_facts(self._table, facts)
        self.count, found, self.steps, self.finished_cost, self.bodies = facts
        pairs = (ctypes.c_int32 * (2 * max(1, found)))()
        self._lib.table_hits(self._table, pairs)
        reach = (ctypes.c_int32 * max(1, len(starts)))()
        self._lib.table_reach(self._table, reach)
        self.reach = list(reach[: len(starts)])
        self.hits: list[list[int]] = [[] for _ in starts]
        for k in range(found):
            self.hits[pairs[2 * k]].append(pairs[2 * k + 1])

    def close(self) -> None:
        if self._table:
            self._lib.table_free(self._table)
            self._table = None

    def __enter__(self) -> Table:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _numbers(self, entry: int) -> list[int]:
        out = (ctypes.c_int32 * 5)()
        self._lib.table_entry(self._table, entry, out)
        return list(out)

    def cost(self, entry: int) -> int:
        return self._numbers(entry)[4]

    def values(self, entry: int) -> tuple[int | Failure, ...]:
        out = (ctypes.c_int64 * self.positions)()
        self._lib.table_values(self._table, entry, out)
        return tuple(FAILURES.get(value, value) for value in out)

    def _body(self, number: int) -> Program:
        out = (ctypes.c_int32 * 4)()
        self._lib.table_body(self._table, number, out)
        a, b, _, code = out
        name = OPERATIONS[code]
        if name == "const":
            return a
        return name if name in ("n", "s", "i") else (name, self._body(a), self._body(b))

    def program(self, entry: int) -> Program:
        a, b, c, code, _ = self._numbers(entry)
        name = OPERATIONS[code]
        if name == "const":
            return a
        if name == "n":
            return name
        if name in ("sum", "prod"):
            return (name, self.program(a))
        if name == "if":
            return (name, self.program(a), self.program(b), self.program(c))
        if name == "loop":
            return (name, self._body(a), self.program(b), self.program(c))
        return (name, self.program(a), self.program(b))
