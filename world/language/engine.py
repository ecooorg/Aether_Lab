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
from dataclasses import dataclass
from pathlib import Path

from world.language.reader import Program, expand
from world.language.reference import Failure, Outcome

SOURCE = Path(__file__).with_name("engine.c")
OPERATIONS = (
    ("const", "n", "s", "i", "a", "first", "add", "sub", "mul", "div", "mod", "if", "sum", "prod", "loop", "piece")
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
            "positions", "most", "shown", "sequences", "close_rows", "most_cost", "body_cost", "body_room")),
        ("budget", ctypes.c_int64),
        ("terms", Int64),
        ("from", Int32),
        ("room", Int32),
        ("price", Int32),
        ("edge", Int32),
        ("pieces", Int64),
        ("piece_price", Int32),
        ("piece_count", ctypes.c_int),
    ]


@functools.cache
def library() -> ctypes.CDLL:
    text = SOURCE.read_bytes()
    folder = Path(os.environ.get("AETHER_ENGINE_CACHE") or Path(tempfile.gettempdir()) / f"aether-engine-{os.getuid()}")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = folder / f"engine-{hashlib.sha256(text).hexdigest()[:16]}.so"
    if not target.is_file():
        made = target.with_suffix(f".{os.getpid()}")
        subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(made), str(SOURCE), "-lm"], check=True)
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
    lib.longer_recurrences.argtypes = [
        Int64, ctypes.c_int, ctypes.c_int, ctypes.c_int64, ctypes.c_int, ctypes.c_int64, Int64, Int64]
    lib.longer_recurrences.restype = ctypes.c_int
    lib.polynomial_recurrences.argtypes = lib.longer_recurrences.argtypes
    lib.polynomial_recurrences.restype = ctypes.c_int
    lib.finder_build.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.finder_build.restype = ctypes.c_void_p
    lib.finder_free.argtypes = [ctypes.c_void_p]
    lib.simplify.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, Int64, ctypes.c_int, Int32, Int32, Int32, ctypes.c_int, Int32, ctypes.c_int,
        ctypes.c_int, ctypes.c_int64, Int32, Int32,
    ]
    lib.simplify.restype = ctypes.c_int64
    floats = ctypes.POINTER(ctypes.c_float)
    lib.net_score.argtypes = [
        Int32, ctypes.c_int, ctypes.c_int, floats, ctypes.c_int, ctypes.c_int, floats, ctypes.c_int, floats, floats,
        ctypes.c_int, floats, ctypes.c_float, floats,
    ]
    lib.net_score.restype = ctypes.c_int64
    lib.top_sums.argtypes = [floats, ctypes.c_int, floats, ctypes.c_int, ctypes.c_int64, Int32]
    lib.top_sums.restype = ctypes.c_int64
    lib.meet_build.argtypes = [
        Int64, ctypes.c_int, Int64, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_uint64), ctypes.c_int64,
        ctypes.c_int64,
    ]
    lib.meet_build.restype = ctypes.c_void_p
    lib.meet_facts.argtypes = [ctypes.c_void_p, Int64]
    lib.meet_free.argtypes = [ctypes.c_void_p]
    lib.meet_search.argtypes = [
        ctypes.c_void_p, Int64, ctypes.c_int, Int64, Int32, Int64, ctypes.c_int, Int32, Int64, ctypes.c_int, Int32,
        ctypes.c_int, ctypes.c_int, ctypes.c_int64, Int32,
    ]
    lib.meet_search.restype = ctypes.c_int64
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


def longer_recurrence(weights: Sequence[int], constant: int) -> Program | None:
    """``a(n) = c1 a(n-1) + ... + ck a(n-k) + constant`` as a program that starts with the k shown terms."""
    total: Program | None = None
    for factor, value in [*((c, ("a", back)) for back, c in enumerate(weights, start=1)), (constant, 1)]:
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
    for position in range(len(weights) - 1, 0, -1):
        rule = ("if", ("sub", "n", number(position)), rule, ("first", position))
    return ("if", "n", rule, ("first", 0))


def longer_recurrences(
    starts: Sequence[Sequence[int]], *, budget: int, reach: int = 20, spare: int = 0
) -> tuple[list[list[Program]], int]:
    """For every start the shortest linear recurrence over three to six earlier terms that fits, and the steps.

    ``spare`` asks for so many more equations than unknown weights: a rule with none left over has proven nothing.
    """
    if not starts:
        return [], 0
    shown = len(starts[0])
    terms = (ctypes.c_int64 * (shown * len(starts)))(*(x for start in starts for x in start))
    out, steps = (ctypes.c_int64 * (9 * len(starts)))(), (ctypes.c_int64 * 1)()
    rows = library().longer_recurrences(terms, len(starts), shown, reach, spare, budget, out, steps)
    found: list[list[Program]] = [[] for _ in starts]
    for k in range(rows):
        sequence, order, *weights, constant = out[9 * k : 9 * k + 9]
        program = longer_recurrence(weights[:order], constant)
        if program is not None:
            found[sequence].append(program)
    return found, steps[0]


def _polynomial(weights: Sequence[int]) -> Program | None:
    """``c0 + c1 n + c2 n n + ...`` as a program; None when a constant would be long."""
    total: Program | None = None
    for degree, factor in enumerate(weights):
        if factor == 0:
            continue
        size = number(abs(factor))
        if size is None:
            return None
        part: Program = size
        for place in range(degree):
            part = "n" if place == 0 and abs(factor) == 1 else ("mul", part, "n")
        if total is None:
            total = part if factor > 0 else ("sub", 0, part)
        else:
            total = ("add" if factor > 0 else "sub", total, part)
    return 0 if total is None else total


def polynomial_recurrence(order: int, degree: int, weights: Sequence[int]) -> Program | None:
    """``r(n) a(n) = p1(n) a(n-1) + ... + pk(n) a(n-k)`` as a program that starts with the k shown terms."""
    parts = [_polynomial(weights[i * (degree + 1) : (i + 1) * (degree + 1)]) for i in range(order + 1)]
    if any(part is None for part in parts):
        return None
    lead, *factors = parts
    total: Program | None = None
    for back, factor in enumerate(factors, start=1):
        if factor == 0:
            continue
        part = ("a", back) if factor == 1 else ("mul", factor, ("a", back))
        total = part if total is None else ("add", total, part)
    rule: Program = 0 if total is None else total
    if lead != 1:
        rule = ("div", rule, lead)
    for position in range(order - 1, 0, -1):
        rule = ("if", ("sub", "n", number(position)), rule, ("first", position))
    return ("if", "n", rule, ("first", 0))


def polynomial_recurrences(
    starts: Sequence[Sequence[int]], *, budget: int, reach: int = 200, spare: int = 1
) -> tuple[list[list[Program]], int]:
    """For every start the simplest recurrence with polynomial coefficients that fits, and the steps.

    ``spare`` asks for so many more equations than it takes to fix the coefficients.
    """
    if not starts:
        return [], 0
    shown = len(starts[0])
    terms = (ctypes.c_int64 * (shown * len(starts)))(*(x for start in starts for x in start))
    out, steps = (ctypes.c_int64 * (12 * len(starts)))(), (ctypes.c_int64 * 1)()
    rows = library().polynomial_recurrences(terms, len(starts), shown, reach, spare, budget, out, steps)
    found: list[list[Program]] = [[] for _ in starts]
    for k in range(rows):
        sequence, order, degree, *weights = out[12 * k : 12 * k + 12]
        program = polynomial_recurrence(order, degree, weights)
        if program is not None:
            found[sequence].append(program)
    return found, steps[0]


def even_prices() -> list[int]:
    return [1] * len(OPERATIONS)


class Table:
    """All short programs without earlier terms, cheapest first, equal results kept once.

    ``starts`` are the shown terms of sequences. ``hits[k]`` lists the entries that begin
    like ``starts[k]``, cheapest first. ``reach[k]`` is how many first terms some entry has in common with it, counted
    in steps of a quarter from one half of the start upwards; it is counted for the first ``close_rows`` starts.

    ``first[k]`` (0, 1 or 2) says from which position on ``starts[k]`` counts; what stands before is ignored. In this
    way a rest of a sequence that is defined only later can be looked up as well.

    ``pieces`` are programs without earlier terms that enter the table as if they were one value of the price given
    beside each. Larger programs are built from them; ``program`` writes them out again.
    """

    def __init__(
        self,
        starts: Sequence[Sequence[int]] = (),
        *,
        budget: int,
        most: int = 1_000_000,
        positions: int = 24,
        per_sequence: int | Sequence[int] = 8,
        first: Sequence[int] | None = None,
        close_rows: int | None = None,
        most_cost: int = 60,
        body_cost: int = 5,
        price: Sequence[int] | None = None,
        edge: Sequence[int] | None = None,
        pieces: Sequence[tuple[Program, int]] = (),
    ) -> None:
        shown = len(starts[0]) if starts else 0
        if any(len(start) != shown for start in starts):
            raise ValueError("all sequences must show the same number of terms")
        many = len(OPERATIONS)
        self._terms = (ctypes.c_int64 * max(1, shown * len(starts)))(*(x for start in starts for x in start))
        self._price = (ctypes.c_int32 * many)(*(price or even_prices()))
        self._edge = (ctypes.c_int32 * (3 * many * many))(*(edge or ()))
        rows = max(1, len(starts))
        room = [per_sequence] * rows if isinstance(per_sequence, int) else per_sequence
        if len(room) < len(starts) or (first is not None and len(first) != len(starts)):
            raise ValueError("first and per_sequence need one entry for every start")
        if first is not None and not set(first) <= {0, 1, 2}:
            raise ValueError("starts may begin to count at position 0, 1 or 2")
        self._first = (ctypes.c_int32 * rows)(*(first or ()))
        self._room = (ctypes.c_int32 * rows)(*room)
        close = len(starts) if close_rows is None else min(close_rows, len(starts))
        self._pieces = [program for program, _ in pieces]
        made = [evaluate(program, positions) for program in self._pieces]
        raw = {reason: value for value, reason in FAILURES.items()}
        numbers = [raw.get(value, value) for one in made for value in one.values]
        self._piece_values = (ctypes.c_int64 * max(1, len(numbers)))(*numbers)
        self._piece_price = (ctypes.c_int32 * max(1, len(pieces)))(*(cost for _, cost in pieces))
        learned = sum(one.steps for one in made)
        settings = _Settings(
            positions, most, shown, len(starts), close, most_cost, body_cost, 4000, max(0, budget - learned),
            self._terms, self._first, self._room, self._price, self._edge, self._piece_values, self._piece_price,
            len(pieces),
        )
        self.positions = positions
        self._lib = library()
        self._finder: tuple[int, int] | None = None
        self._table = self._lib.table_build(ctypes.byref(settings))
        facts = (ctypes.c_int64 * 5)()
        self._lib.table_facts(self._table, facts)
        self.count, found, self.steps, self.finished_cost, self.bodies = facts
        self.steps += learned
        pairs = (ctypes.c_int32 * (2 * max(1, found)))()
        self._lib.table_hits(self._table, pairs)
        reach = (ctypes.c_int32 * max(1, len(starts)))()
        self._lib.table_reach(self._table, reach)
        self.reach = list(reach[: len(starts)])
        self.hits: list[list[int]] = [[] for _ in starts]
        for k in range(found):
            self.hits[pairs[2 * k]].append(pairs[2 * k + 1])

    def finder(self, shown: int) -> int:
        """An index of all entries by their first values, made once; needed by ``simplify``."""
        if self._finder is None:
            self._finder = shown, self._lib.finder_build(self._table, shown)
        if self._finder[0] != shown:
            raise ValueError("a table serves one number of shown terms")
        return self._finder[1]

    def close(self) -> None:
        if self._finder is not None:
            self._lib.finder_free(self._finder[1])
            self._finder = None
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

    def pieces_in(self, entry: int) -> list[int]:
        """Numbers of the pieces an entry is built from."""
        found, waiting = set(), [entry]
        while waiting and self._pieces:
            a, b, c, code, _ = self._numbers(waiting.pop())
            name = OPERATIONS[code]
            if name == "piece":
                found.add(a)
            elif name in ("sum", "prod"):
                waiting.append(a)
            elif name == "loop":
                waiting += [b, c]
            elif name == "if":
                waiting += [a, b, c]
            elif name not in ("const", "n"):
                waiting += [a, b]
        return sorted(found)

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
        if name == "piece":
            return self._pieces[a]
        if name in ("sum", "prod"):
            return (name, self.program(a))
        if name == "if":
            return (name, self.program(a), self.program(b), self.program(c))
        if name == "loop":
            return (name, self._body(a), self.program(b), self.program(c))
        return (name, self.program(a), self.program(b))


MOVES = ("minus", "from", "plus", "over", "times")
Move = tuple[str, int]  # kind and number of the operand
Plan = tuple[Move, ...]  # one or two moves


@dataclass(frozen=True)
class Found:
    """A rest that is in the table: undoing the plan around the entry gives a program for the sequence."""

    price: int
    plan: int
    entry: int
    first: int


def undo(plan: Plan, operands: Sequence[Program], rest: Program, first: int) -> Program:
    """The program for the whole sequence, given one for the rest."""
    for kind, number_ in reversed(plan):
        s = operands[number_]
        if kind == "minus":
            rest = ("add", rest, s)
        elif kind == "from":
            rest = ("sub", s, rest)
        elif kind == "plus":
            rest = ("sub", rest, s)
        else:
            rest = ("mul" if kind == "over" else "div", rest, s)
    if first == 2:
        rest = ("if", ("sub", "n", 1), rest, ("first", 1))
    return ("if", "n", rest, ("first", 0)) if first else rest


def simplify(
    table: Table,
    starts: Sequence[Sequence[int]],
    operands: Sequence[Program],
    plans: Sequence[Plan],
    *,
    prices: Sequence[int],
    budget: int,
    keep: int = 8,
) -> tuple[list[list[Found]], list[int], int]:
    """Tries the plans, in their order, on every start.

    Returns the finds of every start, cheapest first, how often each plan was tried, and the steps used.
    """
    if not starts or not plans:
        return [[] for _ in starts], [0] * len(plans), 0
    shown, lib = len(starts[0]), library()
    codes = [encode(program) for program in operands]
    begin = [0]
    for code in codes:
        begin.append(begin[-1] + len(code))
    flat = [x for code in codes for x in code]
    rows = [x for plan in plans for x in (
        *(y for kind, number_ in plan for y in (MOVES.index(kind), number_)), *((-1, 0) if len(plan) == 1 else ()))]
    found = (ctypes.c_int32 * (4 * keep * len(starts)))()
    tried = (ctypes.c_int32 * len(plans))()
    steps = lib.simplify(
        table._table, table.finder(shown),
        (ctypes.c_int64 * (shown * len(starts)))(*(x for start in starts for x in start)),
        len(starts), (ctypes.c_int32 * len(flat))(*flat), (ctypes.c_int32 * len(begin))(*begin),
        (ctypes.c_int32 * len(prices))(*prices), len(operands), (ctypes.c_int32 * len(rows))(*rows), len(plans),
        keep, budget, found, tried)
    finds = []
    for k in range(len(starts)):
        mine = [found[4 * (k * keep + j) : 4 * (k * keep + j) + 4] for j in range(keep)]
        finds.append([Found(*row) for row in mine if row[0] >= 0])
    return finds, list(tried), steps


# the order of the forms in engine.c: the program itself, its sum, its product, then binary operations
FORWARD = (
    *((None, False), ("sum", False), ("prod", False)),
    *((name, False) for name in ("add", "sub", "mul", "div", "mod")),
    *((name, True) for name in ("sub", "div", "mod")),
)


@dataclass(frozen=True)
class Pieces:
    """Programs without earlier terms with their first values and prices, simplest first."""

    programs: Sequence[Program]
    values: Sequence[Sequence[int]]
    prices: Sequence[int]


def meet(
    starts: Sequence[Sequence[int]], library_: Pieces, small: Pieces, *, budget: int, keep: int = 8,
    taken: Pieces | None = None, forward_operands: int | None = None, extra: Pieces | None = None,
    chosen: Sequence[tuple[int, int, int]] = (),
) -> tuple[list[list[Program]], int]:
    """Programs for the starts that are one operation on a library program, plus at most one move.

    The move takes a small operand or a program of ``taken`` (by default the library itself) away, and the
    forward operation may be limited to the first ``forward_operands`` small operands. ``chosen`` names
    further single forward operations on ``extra`` programs, best first: (row, number in ``FORWARD``, small
    operand). Returns the programs of every start, cheapest first, and the steps used. Building the meeting
    point is paid from the same budget.
    """
    if not starts or not library_.programs or not small.programs:
        return [[] for _ in starts], 0
    shown, lib = len(starts[0]), library()

    def flat(rows: Sequence[Sequence[int]]) -> ctypes.Array:
        return (ctypes.c_int64 * (shown * len(rows)))(*(x for row in rows for x in row[:shown]))

    bases, operands = len(library_.programs), len(small.programs)
    taken = library_ if taken is None else taken
    others = len(taken.programs)
    pieces, short, moved = flat(library_.values), flat(small.values), flat(taken.values)
    every = [*library_.programs, *(extra.programs if extra else ())]
    cost = [*library_.prices, *(extra.prices if extra else ())]
    if extra:
        pieces = flat([*library_.values, *extra.values])
    if any(not (0 <= row < len(every) - bases and 0 <= form < len(FORWARD) and 0 <= operand < operands)
           for row, form, operand in chosen):
        raise ValueError("a chosen entry is out of range")
    codes = (ctypes.c_uint64 * len(chosen))(*((bases + row) << 24 | operand << 4 | form
                                              for row, form, operand in chosen))
    made = lib.meet_build(pieces, bases, short, min(operands, forward_operands or operands), shown, codes,
                          len(chosen), budget)
    try:
        facts = (ctypes.c_int64 * 2)()
        lib.meet_facts(made, facts)
        found = (ctypes.c_int32 * (6 * keep * len(starts)))()
        prices = (ctypes.c_int32 * len(cost))(*cost)
        steps = facts[1] + lib.meet_search(
            made, flat(starts), len(starts), pieces, prices, moved, others,
            (ctypes.c_int32 * others)(*taken.prices), short, operands, (ctypes.c_int32 * operands)(*small.prices),
            shown, keep, budget - facts[1], found)
    finally:
        lib.meet_free(made)
    programs = [*small.programs, *taken.programs]
    answers = []
    for k in range(len(starts)):
        mine = []
        for j in range(keep):
            price, kind, away, base, form, operand = found[6 * (k * keep + j) : 6 * (k * keep + j) + 6]
            if price < 0:
                break
            name, flipped = FORWARD[form]
            rest = every[base]
            if name in ("sum", "prod"):
                rest = (name, rest)
            elif name:
                other = small.programs[operand]
                rest = (name, other, rest) if flipped else (name, rest, other)
            mine.append(rest if kind < 0 else undo(((MOVES[kind], away),), programs, rest, 0))
        answers.append(mine)
    return answers, steps


MADDS_PER_STEP = 32  # the price of a network's arithmetic (development plan, phase 3)


@dataclass(frozen=True)
class Net:
    """Weights of a small network: a vector for every name, one hidden layer, one output; all as flat rows."""

    vocabulary: int
    width: int
    features: int
    hidden: int
    vectors: Sequence[float]
    first: Sequence[float]
    first_bias: Sequence[float]
    second: Sequence[float]
    second_bias: float

    def madds(self, rows: int, most: int) -> int:
        """At most so many multiply-adds for ``rows`` rows with up to ``most`` names each."""
        return rows * (most * self.width + self.hidden * (self.width + self.features + 1))


def score(net: Net, names: Sequence[Sequence[int]], numbers: Sequence[Sequence[float]]) -> tuple[list[float], int]:
    """The network's output for every row, and the steps the arithmetic costs."""
    rows = len(names)
    if not rows:
        return [], 0
    most = max(1, max(len(row) for row in names))
    if len(numbers) != rows or any(len(row) != net.features for row in numbers):
        raise ValueError("every row needs its numbers, as many as the network takes")
    inputs = net.width + net.features
    sizes = (len(net.vectors), len(net.first), len(net.first_bias), len(net.second))
    if sizes != (net.vocabulary * net.width, net.hidden * inputs, net.hidden, net.hidden):
        raise ValueError("the weights do not fit the sizes of the network")

    def floats(values: Sequence[float], count: int) -> ctypes.Array:
        return (ctypes.c_float * count)(*values)

    flat = (ctypes.c_int32 * (rows * most))(*(x for row in names for x in (*row, *[-1] * (most - len(row)))))
    out = (ctypes.c_float * rows)()
    done = library().net_score(
        flat, rows, most, floats(net.vectors, sizes[0]), net.vocabulary, net.width,
        floats([x for row in numbers for x in row], rows * net.features), net.features, floats(net.first, sizes[1]),
        floats(net.first_bias, net.hidden), net.hidden, floats(net.second, net.hidden), net.second_bias, out,
    )
    if done < 0:
        raise MemoryError("no room for the network")
    return list(out), -(-done // MADDS_PER_STEP)


def best_pairs(first: Sequence[float], second: Sequence[float], keep: int) -> list[tuple[int, int]]:
    """The ``keep`` pairs (i, j) with the largest first[i] + second[j], largest first."""
    keep = min(keep, len(first) * len(second))
    if keep <= 0:
        return []
    pairs = (ctypes.c_int32 * (2 * keep))()
    made = library().top_sums(
        (ctypes.c_float * len(first))(*first), len(first), (ctypes.c_float * len(second))(*second), len(second),
        keep, pairs,
    )
    if made < 0:
        raise MemoryError("no room for the pairs")
    flat = pairs[: 2 * made]
    return list(zip(flat[0::2], flat[1::2], strict=True))
