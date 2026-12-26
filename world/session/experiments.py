"""What the agent may ask of the world by itself: checks of links between sequences, and tasks of its own.

Rules: docs/WORLD_SPECIFICATION.md in ecooorg/Aether, section 11. Results are kept apart from matches everywhere.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from world.language import Failure, Program, ProgramError, engine, write
from world.language.reader import read_with, uses_terms
from world.language.reference import Value, _apply
from world.pack.load import SHOWN, Entry

LINK_NAMES = frozenset({"n", "x", "y"})  # x: the term of A that belongs to position n; y: the one before it
MOST_CHECKS, MOST_TASKS = 200, 300
LEAST_COMMON = 18  # terms of B that a claim must cover; at least six of them were never shown
POSITIONS = 24
TASK_SHARE = 0.15  # most steps for own tasks


class NotAllowed(ValueError):
    """The world does not carry out this experiment."""


@dataclass(frozen=True)
class Link:
    """Claim: term ``n`` of ``target`` is ``program``, where x is term ``offset + stride * n`` of ``source``."""

    source: str
    target: str
    program: Program
    stride: int = 1
    offset: int = 0


@dataclass(frozen=True)
class Task:
    """A riddle: the sequence that ``program`` makes, begun with ``first`` where it uses earlier terms."""

    program: Program
    first: tuple[int, ...] = ()


def derive(link: Link, terms: Sequence[int]) -> list[Value]:
    """The terms that the claim foretells for its target, as far as those of the source reach."""
    count = max(0, (len(terms) - 1 - link.offset) // link.stride + 1)
    totals: dict[tuple[int, ...], Value] = {}

    def at(part: Program, n: int, path: tuple[int, ...]) -> Value:
        if isinstance(part, int):
            return part
        place = link.offset + link.stride * n
        if part in ("n", "x", "y"):
            return n if part == "n" else terms[place] if part == "x" else (
                terms[place - 1] if place else Failure("no_term"))
        values = [at(x, n, (*path, k)) for k, x in enumerate(part[1:])]
        if part[0] == "if":
            return values[0] if isinstance(values[0], Failure) else values[1] if values[0] > 0 else values[2]
        if part[0] in ("sum", "prod"):
            before = totals.get(path, 0 if part[0] == "sum" else 1)
            totals[path] = _apply("add" if part[0] == "sum" else "mul", before, values[0])
            return totals[path]
        return _apply(part[0], *values)

    return [at(link.program, n, ()) for n in range(count)]


def check_link(link: Link, entries: Mapping[str, Entry]) -> bool:
    """Whether the claim holds on every known term. Nothing else is told."""
    if not {link.source, link.target} <= entries.keys() or link.source == link.target:
        raise NotAllowed("a link joins two different sequences of this run")
    one, two = entries[link.source], entries[link.target]
    if {one.use, two.use} != {"practice"}:
        raise NotAllowed("links are checked on practice sequences only")
    if not (1 <= link.stride <= 3 and 0 <= link.offset <= 3):
        raise NotAllowed("stride 1 to 3, offset 0 to 3")
    text = write(link.program)
    if any(word in text for word in ("loop", "first", "piece", "(a ")):
        raise NotAllowed("a link is made of x, y, n, numbers, sums and the basic operations")
    try:
        read_with(text, LINK_NAMES)
    except ProgramError as error:
        raise NotAllowed(str(error)) from error
    if "x" not in text.replace("(", " ").replace(")", " ").split():
        raise NotAllowed("the claim does not use its source")
    if link.program == "x" and link.stride == 1:
        raise NotAllowed("equal and shifted sequences are no discovery")
    made = derive(link, one.terms)
    common = min(len(made), len(two.terms))
    if common < LEAST_COMMON:
        raise NotAllowed("too few common terms")
    if made[:SHOWN] != list(two.terms[:SHOWN]):
        raise NotAllowed("the shown terms refute this claim already")
    return made[:common] == list(two.terms[:common])


def pose(task: Task) -> tuple[int, ...]:
    """The terms of a task; refuses what teaches nothing."""
    text = write(task.program)
    read_with(text, frozenset({"n"}))
    if uses_terms(task.program) != bool(task.first) or len(task.first) > 2:
        raise NotAllowed("first terms are given exactly when the program uses earlier ones")
    values = engine.evaluate(task.program, POSITIONS, task.first).values
    if any(isinstance(value, Failure) for value in values) or values[: len(task.first)] != task.first:
        raise NotAllowed("the program does not make a sequence")
    if len(set(values[:SHOWN])) < 4:
        raise NotAllowed("too plain")
    return values


def solves(program: Program, terms: Sequence[int], pieces: Mapping[str, Program]) -> bool:
    return engine.evaluate(program, POSITIONS, terms[:SHOWN], dict(pieces)).values == tuple(terms)
