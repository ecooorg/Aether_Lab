"""The tools of ``workshop.c`` for participants. Programs are texts of ``lang3``."""

from __future__ import annotations

import ctypes
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence

import numpy as np

from tournament.lang3 import ARITY, CODE, LETTERS, SHOWN, Listing, library

MOST, CONTEXTS, SYMBOLS, OPS = 120, 72, 256, len(LETTERS)
HOLES = {"p": 14, "q": 15}  # the inputs of a template
FUEL = 3_000  # steps for one term while searching
FAILED = -(2**63)
I32, I64, U64, P = ctypes.c_int32, ctypes.c_int64, ctypes.c_uint64, ctypes.c_void_p


class Hit(ctypes.Structure):
    _fields_ = [("task", I32), ("len", I32), ("source", I32), ("how", I32), ("code", I32 * MOST)]


HITS = 20_000
HIT = np.dtype([("task", "i4"), ("len", "i4"), ("source", "i4"), ("how", "i4"), ("code", "i4", MOST)])
_SIGNATURES = {
    "tasks_new": (P, [P, I32]),
    "tasks_free": (None, [P]),
    "draw_run": (I32, [P, P, I32, P, P, P, I32, I64, I64, U64, P, I32, P]),
    "draw_each": (I32, [P, P, I32, I64, I64, U64, P, I32, P]),
    "draw_many": (I32, [P, I32, P, P, P, I32, I32, I64, U64, P, P, P, P]),
    "change_run": (I32, [P, P, P, P, I32, P, I64, I64, U64, P, I32, P]),
    "edit_run": (I32, [P, P, P, I32, P, P, P, I32, P, I32, I64, I64, U64, P, I32, P]),
    "archive_new": (P, [I32]),
    "archive_free": (None, [P]),
    "archive_count": (I32, [P]),
    "archive_get": (I32, [P, I32, P, P]),
    "archive_add": (I32, [P, P, I32, I32]),
    "archive_run": (I32, [P, P, P, I32, I32, I32, I64, I64, U64, P, I32, P]),
    "table_list": (P, [P]),
    "table_codes": (P, [P, P, I32, I64]),
    "table_free": (None, [P]),
    "table_look": (None, [P, P, I32, I32, I32, P]),
    "join": (I32, [P, P, I32, P, I32, P, I32, I32, I64, P, I32, P]),
    "rules_new": (P, [I32, I32]),
    "rules_free": (None, [P]),
    "rules_run": (I32, [P, I64, I32]),
    "rules_list": (P, [P]),
    "rules_facts": (None, [P, P]),
    "rules_nodes": (None, [P, P, P]),
    "rules_from": (None, [P, P]),
    "rules_load": (None, [P, P, P, I32, P, I32, I64]),
    "shapes_get": (I32, [P, P, P, I32]),
    "shapes_put": (None, [P, P, P, I32]),
}


def lib() -> ctypes.CDLL:
    made = library()
    if not hasattr(made, "ready"):
        for name, (result, inputs) in _SIGNATURES.items():
            getattr(made, name).restype, getattr(made, name).argtypes = result, inputs
        made.ready = True
    return made


def ptr(array: np.ndarray) -> int:
    return array.ctypes.data


def letters(code: Iterable[int]) -> str:
    return "".join(LETTERS[c] for c in code)


def pack(texts: Sequence[str]) -> tuple[np.ndarray, np.ndarray]:
    """Texts, templates included, as one row of numbers with the places where each begins."""
    names = {**CODE, **HOLES}
    flat = np.fromiter((names[c] for text in texts for c in text), np.int32)
    at = np.zeros(len(texts) + 1, np.int32)
    np.cumsum([len(text) for text in texts], out=at[1:]) if texts else None
    return np.concatenate([flat, np.zeros(1, np.int32)]), at


def spans(text: str) -> list[int]:
    """For every letter the place where the part that ends there begins."""
    stack, out = [], []
    for k, letter in enumerate(text):
        n = ARITY.get(letter, 0)
        begin = stack[-n] if n else k
        if n:
            del stack[-n:]
        stack.append(begin)
        out.append(begin)
    return out


def put_free(text: str, x: str, y: str = "A") -> str:
    """The program with other values for its own x and y; those bound inside loops stay."""
    out: list[str] = []
    for letter in text:
        n = ARITY[letter]
        parts = out[len(out) - n :]
        del out[len(out) - n :]
        out.append((letter, parts))

    def write(node, bound: bool) -> str:
        letter, parts = node
        if letter in "KL":
            return letter if bound else x if letter == "K" else y
        own = {"J": 1, "N": 2, "M": 1}.get(letter, 0)
        return "".join(write(p, bound or k < own) for k, p in enumerate(parts)) + letter

    return write(out[0], False)


def number(value: int) -> str:
    """A short program for a whole number."""
    if value < 0:
        return "A" + number(-value) + "E"
    if value < 3:
        return "ABC"[value]
    root = int(value**0.5)
    if root * root == value and value > 4:
        return number(root) + number(root) + "F"
    return number(value // 2) + "CF" + ("BD" if value % 2 else "") if value > 3 else "CBD"


class Weights:
    """How often which operation or template stands at which place, learned from programs."""

    def __init__(self, templates: Sequence[str] = (), leaf: float = 0.55) -> None:
        self.templates = list(templates)
        self.table = np.zeros((CONTEXTS, SYMBOLS))
        self.table[:, :5] = leaf / 5 * np.array([0.6, 1, 0.8, 1.8, 0.8])
        self.table[:, 5:OPS] = (1 - leaf) / 9 * np.array([1.4, 1.4, 1.4, 1, 1, 0.9, 1.1, 0.4, 0.4])
        self.table[0, :5] *= 0.05
        if templates:
            self.table[:, OPS : OPS + len(templates)] = 0.15 / len(templates)

    @staticmethod
    def counts(programs: Iterable[str], worth: Callable[[str], float] = lambda text: 1.0) -> np.ndarray:
        made = np.zeros((CONTEXTS, SYMBOLS))
        for text in programs:
            stack: list[int] = []
            w = worth(text)
            for letter in text:
                n = ARITY[letter]
                for k, child in enumerate(stack[len(stack) - n :]):
                    made[1 + CODE[letter] * 5 + k, child] += w
                del stack[len(stack) - n :]
                stack.append(CODE[letter])
            made[0, stack[0]] += w
        made[CONTEXTS - 1] = made[1:-1].sum(0) * 0.02
        return made

    def learned(self, counts: np.ndarray, strength: float = 40.0) -> Weights:
        made = Weights(self.templates)
        base = self.table / self.table.sum(1, keepdims=True)
        made.table = (counts + strength * base) / (counts.sum(1, keepdims=True) + strength)
        return made

    def parts(self) -> tuple[np.ndarray, int, np.ndarray, np.ndarray, np.ndarray]:
        text, at = pack(self.templates)
        holes = np.array([1 + ("q" in t) if "p" in t else 0 for t in self.templates] or [0], np.int32)
        n = OPS + len(self.templates)
        return np.ascontiguousarray(np.cumsum(self.table, 1)), n, text, at, holes


class Tasks:
    """Sequences found by their first 12 terms."""

    def __init__(self, rows: Sequence[Sequence[int]]) -> None:
        self.count = len(rows)
        self.terms = np.array(rows, np.int64).reshape(-1, SHOWN)
        self.at = lib().tasks_new(ptr(self.terms), self.count)
        self._room = np.zeros(HITS, HIT)
        self.made = 0  # programs tried

    def __del__(self) -> None:
        if getattr(self, "at", None):
            lib().tasks_free(self.at)

    def _call(self, name: str, *before) -> list[tuple[int, str, int, int]]:
        made = I64()
        n = getattr(lib(), name)(*before, ptr(self._room), HITS, ctypes.addressof(made))
        self.made += made.value
        rows = self._room[:n]
        return [(int(r["task"]), letters(r["code"][: r["len"]]), int(r["source"]), int(r["how"])) for r in rows]

    def draw(self, weights: Weights, steps: int, seed: int, longest: int = 40) -> list[tuple[int, str, int, int]]:
        w, n, text, at, holes = weights.parts()
        return self._call("draw_run", self.at, ptr(w), n, ptr(text), ptr(at), ptr(holes), longest, steps, FUEL, seed)

    def draw_each(self, tables: np.ndarray, steps: int, seed: int, longest: int = 40):
        tables = np.ascontiguousarray(tables, np.float32)
        assert tables.shape == (self.count, CONTEXTS, OPS)
        return self._call("draw_each", self.at, ptr(tables), longest, steps, FUEL, seed)

    def change(self, parents: Sequence[str], worth: Sequence[float], weights: Weights, steps: int, seed: int):
        text, at = pack(parents)
        cum, w = np.cumsum(np.array(worth, float)), weights.parts()[0]
        return self._call("change_run", self.at, ptr(text), ptr(at), ptr(cum), len(parents), ptr(w), steps, FUEL, seed)

    def edit(
        self,
        parents: Sequence[str],
        edits: Sequence[tuple[str, str]],
        worth: Sequence[float],
        weights: Weights,
        steps: int,
        seed: int,
        chance: bool = False,
    ):
        text, at = pack(parents)
        et, ea = pack([half for pair in edits for half in pair])
        cum, w = np.cumsum(np.array(worth, float)), weights.parts()[0]
        return self._call(
            "edit_run",
            self.at,
            ptr(text),
            ptr(at),
            len(parents),
            ptr(et),
            ptr(ea),
            ptr(cum),
            len(edits),
            ptr(w),
            int(chance),
            steps,
            FUEL,
            seed,
        )


class Archive:
    def __init__(self, most: int = 300_000, fine: bool = True) -> None:
        self.at, self.fine = lib().archive_new(most), int(fine)

    def __del__(self) -> None:
        if getattr(self, "at", None):
            lib().archive_free(self.at)

    def __len__(self) -> int:
        return lib().archive_count(self.at)

    def add(self, programs: Iterable[str]) -> None:
        for text in programs:
            code = np.array([CODE[c] for c in text], np.int32)
            lib().archive_add(self.at, ptr(code), len(text), self.fine)

    def programs(self) -> list[tuple[str, int]]:
        code, visits, made = np.zeros(48, np.int32), I32(), []
        for k in range(len(self)):
            n = lib().archive_get(self.at, k, ptr(code), ctypes.addressof(visits))
            made.append((letters(code[:n]), visits.value))
        return made

    def run(self, tasks: Tasks, weights: Weights, steps: int, seed: int, chance: bool = False, grow: bool = True):
        w = weights.parts()[0]
        return tasks._call(
            "archive_run", self.at, tasks.at, ptr(w), int(chance), int(grow), self.fine, steps, FUEL, seed
        )


class Table:
    """Programs with their first 12 values, found by the first 12, 11 or 10 of them."""

    def __init__(self, source: Listing | Sequence[str], fuel: int = FUEL) -> None:
        self._source = source
        if isinstance(source, Listing):
            self.count, self.at = source.count, lib().table_list(source._at)
        else:
            text, at = pack(source)
            self.count, self.at = len(source), lib().table_codes(ptr(text), ptr(at), len(source), fuel)
        address = ctypes.cast(self.at + 8, ctypes.POINTER(P)).contents.value  # Table.v follows count
        self.values = np.ctypeslib.as_array(ctypes.cast(address, ctypes.POINTER(I64)), (max(1, self.count), SHOWN))

    def __del__(self) -> None:
        if getattr(self, "at", None):
            lib().table_free(self.at)

    def text(self, entry: int) -> str:
        return self._source.text(entry) if isinstance(self._source, Listing) else self._source[entry]

    def look(self, rows: np.ndarray, terms: int = SHOWN, keep: int = 3) -> np.ndarray:
        rows = np.ascontiguousarray(rows, np.int64)
        out = np.empty((len(rows), keep), np.int32)
        lib().table_look(self.at, ptr(rows), len(rows), terms, keep, ptr(out))
        return out

    KINDS = ("D", "E", "F", "G", "-")  # target = part + q, part - q, part * q, q / part, q - part

    def join(
        self,
        rows: np.ndarray,
        parts: np.ndarray,
        kinds: Sequence[int] = (0, 1, 2, 3, 4),
        per_row: int = 6,
        steps: int = 10**15,
        most: int = 200_000,
    ) -> tuple[np.ndarray, int]:
        """Rows (row, part, kind, entry) for every way to write a row with one part and one entry of the table."""
        rows, parts = np.ascontiguousarray(rows, np.int64), np.ascontiguousarray(parts, np.int64)
        out, used, k = np.empty((most, 4), np.int32), I64(), np.array(kinds, np.int32)
        n = lib().join(
            self.at,
            ptr(rows),
            len(rows),
            ptr(parts),
            len(parts),
            ptr(k),
            len(k),
            per_row,
            steps,
            ptr(out),
            most,
            ctypes.addressof(used),
        )
        return out[:n].copy(), used.value

    @staticmethod
    def write(part: str, kind: int, rest: str) -> str:
        return (part + rest + "DEF"[kind]) if kind < 3 else (rest + part + ("G" if kind == 3 else "E"))


def draw_many(weights: Weights, count: int, seed: int, longest: int = 30) -> tuple[list[str], np.ndarray]:
    w, n, text, at, holes = weights.parts()
    codes, lens = np.empty((count, MOST), np.int32), np.empty(count, np.int32)
    values, used = np.empty((count, SHOWN), np.int64), I64()
    got = lib().draw_many(
        ptr(w),
        n,
        ptr(text),
        ptr(at),
        ptr(holes),
        longest,
        count,
        FUEL,
        seed,
        ptr(codes),
        ptr(lens),
        ptr(values),
        ctypes.addressof(used),
    )
    return [letters(codes[k, : lens[k]]) for k in range(got)], values[:got]


def templates(programs: Sequence[str], most: int, largest: int = 14) -> list[tuple[float, str]]:
    """Parts that several programs share, with up to two places left open, by the letters they save."""
    found: dict[str, set[int]] = defaultdict(set)
    for k, text in enumerate(programs):
        begin = spans(text)
        for end in range(len(text)):
            start = begin[end]
            if not 3 <= end + 1 - start <= 24:
                continue
            whole = text[start : end + 1]
            inner = [(begin[e], e + 1) for e in range(start, end)]
            if len(whole) <= largest:
                found[whole].add(k)
            for a, b in inner:
                one = text[start:a] + "p" + text[b : end + 1]
                if 3 <= len(one) <= largest:
                    found[one].add(k)
                if len(whole) <= 16:
                    for c, d in inner:
                        if c >= b:
                            two = text[start:a] + "p" + text[b:c] + "q" + text[d : end + 1]
                            if 4 <= len(two) <= largest:
                                found[two].add(k)
    size = lambda t: len(t) - t.count("p") - t.count("q")  # noqa: E731
    ranked = sorted(((len(ids) - 1) * (size(t) - 1), t) for t, ids in found.items() if len(ids) >= 3 and size(t) >= 2)
    return ranked[::-1][:most]
