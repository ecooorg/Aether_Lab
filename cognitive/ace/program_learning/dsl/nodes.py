"""Expression tree, canonical text form and a bounded parser.

Text grammar (s-expressions)::

    expr := INT | NAME | "(" OPNAME [":" INT] expr* ")"

``(sort (unique x))`` and ``(take:3 (reverse (sort x)))`` are programs over the variable ``x``. A call to a
verified library skill is written ``(@skill_id expr)``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .ops import DslError

MAX_TEXT = 2000
MAX_NODES = 64
MAX_DEPTH = 24
_TOKEN = re.compile(r"\(|\)|[^\s()]+")
_NAME = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_OPNAME = re.compile(r"^(@[a-z0-9_]{1,64}|[a-z][a-z0-9_]{0,31})(:-?[0-9]{1,2})?$")


class ParseError(DslError, ValueError):
    pass


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class Const:
    value: int


@dataclass(frozen=True)
class Call:
    op: str
    param: int | None
    args: tuple[Expr, ...]


Expr = Var | Const | Call


def size(expr: Expr) -> int:
    if isinstance(expr, Call):
        return 1 + sum(size(arg) for arg in expr.args)
    return 1


def depth(expr: Expr) -> int:
    if isinstance(expr, Call):
        return 1 + max((depth(arg) for arg in expr.args), default=0)
    return 1


def to_text(expr: Expr) -> str:
    if isinstance(expr, Var):
        return expr.name
    if isinstance(expr, Const):
        return str(expr.value)
    head = expr.op if expr.param is None else f"{expr.op}:{expr.param}"
    return "(" + " ".join([head, *(to_text(arg) for arg in expr.args)]) + ")"


def parse_text(text: str) -> Expr:
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise ParseError("program text too long")
    tokens = _TOKEN.findall(text)
    if not tokens:
        raise ParseError("empty program")
    position = 0
    nodes = 0

    def parse(level: int) -> Expr:
        nonlocal position, nodes
        if level > MAX_DEPTH:
            raise ParseError("program nested too deeply")
        if position >= len(tokens):
            raise ParseError("unexpected end of program")
        nodes += 1
        if nodes > MAX_NODES:
            raise ParseError("program has too many nodes")
        token = tokens[position]
        position += 1
        if token == ")":
            raise ParseError("unexpected ')'")
        if token != "(":
            if re.fullmatch(r"-?[0-9]{1,9}", token):
                return Const(int(token))
            if _NAME.match(token):
                return Var(token)
            raise ParseError(f"bad atom {token[:20]!r}")
        if position >= len(tokens):
            raise ParseError("unexpected end of program")
        head = tokens[position]
        position += 1
        if not _OPNAME.match(head):
            raise ParseError(f"bad operation {head[:20]!r}")
        name, _, raw = head.partition(":")
        param = int(raw) if raw else None
        args: list[Expr] = []
        while position < len(tokens) and tokens[position] != ")":
            args.append(parse(level + 1))
        if position >= len(tokens):
            raise ParseError("missing ')'")
        position += 1
        return Call(name, param, tuple(args))

    expr = parse(0)
    if position != len(tokens):
        raise ParseError("trailing tokens after the program")
    return expr
