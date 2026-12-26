"""Loads the two halves of the agent and names what each must offer."""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from world.language import Program
from world.session.tools import Tools

CHAINS = {"genesis": ("solver", "dreamer"), "reverse": ("explorer", "critic", "homeostat")}
Ask = Callable[[str, int], int | None]  # None when no question is left


@dataclass(frozen=True)
class View:
    """What the agent sees of a sequence: its family, the terms known without a gap, and all that it asked for."""

    id: str
    family: str
    terms: tuple[int, ...]
    asked: Mapping[int, int] = field(default_factory=dict)  # position: term
    forecast: float | None = None  # of the Explorer, told to the Solver with its goals


@dataclass(frozen=True)
class Goal:
    id: str
    forecast: float
    reason: str = "random"
    doubt: float | None = None  # foretold chance that an answer will be withheld as a guess


@dataclass
class Answer:
    """A proposed program, or None; ``closeness`` is the share of shown terms reproduced from the start.

    ``rivals`` counts other programs that fit but go on differently. An answer that is not ``sure`` is a guess: the
    agent learns from its verdict, but it is no claim and counts neither for nor against it in an exam.
    """

    id: str
    program: Program | None
    size: int = 0
    cost: float = 0.0
    steps: int = 0
    closeness: float = 0.0
    by_the_way: bool = False
    rivals: int = 0
    sure: bool = True


@dataclass(frozen=True)
class Doubt:
    """``doubted``: the chance of being wrong is above what is usual for answers."""

    id: str
    chance_wrong: float
    rival: Program | None = None
    doubted: bool = False


@dataclass(frozen=True)
class Result:
    """What came of a goal: the answer given, if any, and the verdict of the world."""

    view: View
    goal: Goal | None
    answer: Answer
    verdict: str | None  # None when no answer was given


@dataclass
class Notes:
    """Messages a half wants on the board besides the usual ones: (sender, kind, body, source)."""

    messages: list[tuple[str, str, dict, str]] = field(default_factory=list)


class Genesis(Protocol):
    pieces: Mapping[str, Program]

    def solve(self, goals: Sequence[View], others: Sequence[View], ask: Ask, tools: Tools) -> list[Answer]: ...
    def reconsider(self, doubts: Sequence[Doubt], ask: Ask, tools: Tools) -> list[Answer]: ...
    def learn(self, results: Sequence[Result]) -> None: ...
    def dream(self, tools: Tools) -> Notes: ...
    def save(self, folder: Path) -> None: ...


class Reverse(Protocol):
    def shares(self) -> dict[str, float]: ...
    def explore(self, views: Sequence[View], count: int, tools: Tools) -> list[Goal]: ...
    def forecast(self, views: Sequence[View], tools: Tools) -> list[float]: ...
    def foretell_doubt(self) -> Mapping[str, float]: ...  # optional; for the sequences forecast last
    def criticise(self, answers: Sequence[Answer], views: Mapping[str, View], tools: Tools) -> list[Doubt]: ...
    def learn(self, results: Sequence[Result]) -> None: ...
    def feel(self, energy: float) -> Notes: ...
    def save(self, folder: Path) -> None: ...


def load(half: str, folder: Path, memory: Path | None, seed: int, without: Sequence[str] = ()) -> Any:
    """``folder`` is ``champion/`` or ``challenger/``; its package offers ``Half``.

    ``memory`` None starts empty. ``without`` names chains to be replaced by their stand-ins, or mechanisms the
    version itself lists in ``Half.SWITCHES``.
    """
    name = f"aether_{half}_{abs(hash(str(folder.resolve()))):x}"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, folder / "__init__.py", submodule_search_locations=[str(folder)])
        if spec is None or spec.loader is None:
            raise ImportError(f"{folder} is not a package")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    version = sys.modules[name].Half
    unknown = set(without) - set(CHAINS[half]) - set(getattr(version, "SWITCHES", ()))
    if unknown:
        raise ValueError(f"{half} has no {sorted(unknown)}")
    return version(memory=memory, seed=seed, without=frozenset(without))
