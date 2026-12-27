"""Reads, checks, measures and writes programs. Nothing is run here.

A program is a nested tuple such as ``("add", ("mul", 2, ("a", 1)), 1)``; the text form is
``(add (mul 2 (a 1)) 1)``. Names are plain strings: ``n`` everywhere, ``s`` and ``i`` inside the body
of a loop, ``p`` and ``q`` inside the body of a piece.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

LANGUAGE_VERSION = "2"  # 2: earlier terms reach back six positions, not two
MOST_NODES = 200  # after pieces are written out
MOST_DEPTH = 60

Program = Any  # int, str or a tuple whose first entry is the name of an operation

BINARY = ("add", "sub", "mul", "div", "mod")
ARITY = {**dict.fromkeys(BINARY, 2), "if": 3, "sum": 1, "prod": 1, "loop": 3}
CONSTANTS = (0, 1, 2)
MOST_BACK = 6  # (a k) for k from 1 and (first k) for k below it
TOKEN = re.compile(r"\s*([()]|[^\s()]+)")


class ProgramError(ValueError):
    """The text or tree is not a program of this language."""


def read(text: str) -> Program:
    """The tree of a program text; raises ``ProgramError`` for anything else."""
    return read_with(text, frozenset({"n"}))


def read_with(text: str, names: frozenset[str]) -> Program:
    """Like ``read``, for texts that may also use other names, such as ``p`` and ``q`` in a piece."""
    if len(text) > 20_000:
        raise ProgramError("text too long")
    tokens = TOKEN.findall(text)
    if "".join(tokens) != re.sub(r"\s+", "", text):
        raise ProgramError("unreadable text")
    place = 0

    def item(depth: int) -> Program:
        nonlocal place
        if depth > MOST_DEPTH:
            raise ProgramError("nested too deeply")
        if place >= len(tokens):
            raise ProgramError("text ends too early")
        token = tokens[place]
        place += 1
        if token == ")":
            raise ProgramError("unexpected )")
        if token != "(":
            return int(token) if token.isdecimal() else token
        parts = []
        while place < len(tokens) and tokens[place] != ")":
            parts.append(item(depth + 1))
        if place >= len(tokens):
            raise ProgramError("missing )")
        place += 1
        return tuple(parts)

    program = item(0)
    if place != len(tokens):
        raise ProgramError("more than one program")
    check(program, names=names, pieces_allowed=True)
    return program


def write(program: Program) -> str:
    if isinstance(program, tuple):
        return "(" + " ".join(write(part) for part in program) + ")"
    return str(program)


def check(
    program: Program,
    *,
    names: frozenset[str] = frozenset({"n"}),
    in_loop: bool = False,
    pieces_allowed: bool = False,
    depth: int = 0,
) -> None:
    """Raises ``ProgramError`` unless the tree follows the grammar."""

    def inner(part: Program, **changes: Any) -> None:
        settings = {"names": names, "in_loop": in_loop, "pieces_allowed": pieces_allowed, "depth": depth + 1}
        check(part, **{**settings, **changes})

    if depth > MOST_DEPTH:
        raise ProgramError("nested too deeply")
    if isinstance(program, bool) or not isinstance(program, int | str | tuple):
        raise ProgramError(f"not a program: {program!r}")
    if isinstance(program, int):
        if program not in CONSTANTS:
            raise ProgramError(f"constant {program} does not exist")
        return
    if isinstance(program, str):
        if program not in names:
            raise ProgramError(f"unknown name {program!r}")
        return
    if not program or not isinstance(program[0], str):
        raise ProgramError("an operation needs a name")
    name, parts = program[0], program[1:]
    if name in ("a", "first"):
        allowed = tuple(range(1, MOST_BACK + 1) if name == "a" else range(MOST_BACK))
        if len(parts) != 1 or parts[0] not in allowed or not isinstance(parts[0], int):
            raise ProgramError(f"({name} k) needs k in {allowed}")
        if in_loop:
            raise ProgramError(f"{name} is not allowed inside a loop body")
        return
    if name == "piece":
        if not pieces_allowed or len(parts) not in (1, 2, 3) or not isinstance(parts[0], str):
            raise ProgramError("a piece needs a name and at most two inputs")
        for part in parts[1:]:
            inner(part)
        return
    if name not in ARITY or len(parts) != ARITY[name]:
        raise ProgramError(f"unknown operation {name!r} with {len(parts)} inputs")
    if in_loop and name in ("sum", "prod", "loop"):
        raise ProgramError(f"{name} is not allowed inside a loop body")
    if name == "loop":
        inner(parts[0], names=names | {"s", "i"}, in_loop=True)
        inner(parts[1])
        inner(parts[2])
        return
    for part in parts:
        inner(part)


def expand(program: Program, pieces: Mapping[str, Program] | None = None) -> Program:
    """The same program with every piece written out; checks the result."""
    pieces = pieces or {}

    def put(body: Program, inputs: tuple[Program, ...]) -> Program:
        if isinstance(body, tuple):
            return tuple(put(part, inputs) if k else part for k, part in enumerate(body))
        if body in ("p", "q"):
            place = "pq".index(body)
            if place >= len(inputs):
                raise ProgramError(f"piece input {body} is missing")
            return inputs[place]
        return body

    def out(part: Program, open_pieces: tuple[str, ...]) -> Program:
        if not isinstance(part, tuple):
            return part
        if part[0] != "piece":
            return (part[0], *(out(x, open_pieces) for x in part[1:]))
        name = part[1]
        if name not in pieces:
            raise ProgramError(f"unknown piece {name!r}")
        if name in open_pieces:
            raise ProgramError(f"piece {name!r} contains itself")
        inputs = tuple(out(x, open_pieces) for x in part[2:])
        return put(out(pieces[name], (*open_pieces, name)), inputs)

    made = out(program, ())
    check(made)
    if size(made) > MOST_NODES:
        raise ProgramError("program too large")
    return made


def size(program: Program) -> int:
    """Operations and values; a piece counts as 1 plus its inputs."""
    if not isinstance(program, tuple):
        return 1
    if program[0] in ("a", "first"):
        return 1
    if program[0] == "piece":
        return 1 + sum(size(part) for part in program[2:])
    return 1 + sum(size(part) for part in program[1:])


def uses_terms(program: Program) -> bool:
    """Whether the program reads terms of a sequence, so that its result depends on the sequence."""
    if not isinstance(program, tuple):
        return False
    return program[0] in ("a", "first") or any(uses_terms(part) for part in program[1:])
