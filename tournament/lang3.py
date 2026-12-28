"""Language 3 of the tournament. A program is a text of letters in postfix order, such as ``X X ADD`` written ``KKD``.

The letters are those of QSynt (Gauthier and Urban), so that outside programs can be used to measure the ceiling:
A B C are 0, 1, 2; K and L the values x and y; D E F G H add, subtract, multiply, whole division, remainder;
I (a b c): b when a <= 0, else c; J (f a b): start with b, a times x := f(x, y = round); N (f g a b c): a times
(x, y) := (f, g) from (b, c), gives x; M (f a): the a-th number m from 0 on with f(m) <= 0.
The term at position n is the value for x = n, y = 0. Nothing here can reach files, the network or Python.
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

from . import lists

LETTERS = "ABCKLDEFGHIJNM"
ARITY = dict(zip(LETTERS, (0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 3, 3, 5, 2), strict=True))
CODE = {letter: k for k, letter in enumerate(LETTERS)}
SHOWN = 12
FAILED = -(2**63)
PER_TERM = 2_000_000  # steps for one term when a program is judged
MOST_LETTERS = 200
I32, I64 = ctypes.c_int32, ctypes.c_int64


@functools.cache
def library() -> ctypes.CDLL:
    source = Path(__file__).with_name("workshop.c")  # contains lang3.c
    mark = hashlib.sha256(source.read_bytes() + source.with_name("lang3.c").read_bytes()).hexdigest()[:16]
    made = Path(tempfile.gettempdir()) / f"aether-lang3-{os.getuid()}-{mark}.so"
    if not made.exists():
        part = made.with_suffix(f".{os.getpid()}")
        subprocess.run(["cc", "-O3", "-w", "-shared", "-fPIC", "-o", str(part), str(source), "-lm"], check=True)
        part.replace(made)
    lib = ctypes.CDLL(str(made))
    lib.run3.restype = lib.list_steps.restype = I64
    lib.run3.argtypes = [ctypes.c_void_p, I32, I32, I64, ctypes.c_void_p]
    lib.at3.restype = None
    lib.at3.argtypes = [ctypes.c_void_p, I32, ctypes.c_void_p, ctypes.c_void_p, I32, I64, ctypes.c_void_p]
    lib.prefix3.argtypes = [ctypes.c_void_p, I32, ctypes.c_void_p, I32, I64, ctypes.c_void_p]
    lib.list3.restype, lib.list3.argtypes = ctypes.c_void_p, [I32, I64, I32]
    for name in ("list_count", "list_steps", "list_longest", "list_free"):
        getattr(lib, name).argtypes = [ctypes.c_void_p]
    lib.list_len.argtypes = [ctypes.c_void_p, I32]
    lib.list_code.argtypes = [ctypes.c_void_p, I32, ctypes.c_void_p, I32]
    lib.list_first.argtypes = [ctypes.c_void_p, I32, ctypes.c_void_p]
    lib.list_look.argtypes = [ctypes.c_void_p, ctypes.c_void_p, I32, I32, ctypes.c_void_p]
    return lib


def _with_lists(text: str) -> bool:
    return "O" in text or "P" in text


def valid(text: str) -> bool:
    if not isinstance(text, str) or not 0 < len(text) <= MOST_LETTERS:
        return False
    if _with_lists(text):
        return lists.valid(text)
    height = 0
    for letter in text:
        if letter not in ARITY or height < ARITY[letter]:
            return False
        height += 1 - ARITY[letter]
    return height == 1


def _code(text: str) -> ctypes.Array:
    return (I32 * len(text))(*(CODE[letter] for letter in text))


def values(text: str, count: int, per_term: int = PER_TERM) -> list[int | None]:
    """The first terms; None where the program fails (too long, too big, division by zero)."""
    if not valid(text):
        raise ValueError("not a program")
    if _with_lists(text):
        return [None if v == FAILED else v for v in lists.values(text, count, per_term)]
    out = (I64 * count)()
    library().run3(_code(text), len(text), count, per_term, out)
    return [None if v == FAILED else v for v in out]


def at(text: str, places: Sequence[tuple[int, int]], fuel: int = 2_000) -> list[int | None]:
    """The program as a function of two values, at any places."""
    if not valid(text) or _with_lists(text):
        raise ValueError("not a program")
    x, y = ((I64 * len(places))(*column) for column in zip(*places, strict=True))
    out = (I64 * len(places))()
    library().at3(_code(text), len(text), x, y, len(places), fuel, out)
    return [None if v == FAILED else v for v in out]


def agrees(text: str, terms: Sequence[int], per_term: int = PER_TERM) -> int:
    """How many first terms the program gives without a mistake."""
    if not valid(text):
        return 0
    if _with_lists(text):
        made = lists.values(text, len(terms), per_term)
        return next((k for k, (a, b) in enumerate(zip(made, terms, strict=True)) if a != b), len(terms))
    return library().prefix3(_code(text), len(text), (I64 * len(terms))(*terms), len(terms), per_term, (I64 * 1)())


class Listing:
    """All short programs in order of length, one for every behaviour. A tool open to every participant."""

    def __init__(self, most: int = 300_000, budget: int = 10**9, longest: int = 38) -> None:
        self._at = library().list3(most, budget, longest)
        self.count, self.steps = library().list_count(self._at), library().list_steps(self._at)
        self.longest = library().list_longest(self._at)  # the last length that was begun

    def text(self, entry: int) -> str:
        out = (I32 * MOST_LETTERS)()
        size = library().list_code(self._at, entry, out, MOST_LETTERS)
        return "".join(LETTERS[c] for c in out[:size])

    def first(self, entry: int) -> tuple[int, ...]:
        out = (I64 * SHOWN)()
        library().list_first(self._at, entry, out)
        return tuple(out)

    def look(self, rows: Sequence[Sequence[int]], keep: int = 4) -> list[list[int]]:
        flat = (I64 * (SHOWN * len(rows)))(*(t for row in rows for t in row[:SHOWN]))
        out = (I32 * (len(rows) * keep))()
        library().list_look(self._at, flat, len(rows), keep, out)
        return [[e for e in out[k * keep : (k + 1) * keep] if e >= 0] for k in range(len(rows))]

    def __del__(self) -> None:
        if getattr(self, "_at", None):
            library().list_free(self._at)
