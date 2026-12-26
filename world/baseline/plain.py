"""The bar to beat: a plain search without memory, and goals drawn at random. Also the stand-ins of all chains."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from world.language import Failure, Program, size
from world.pack.load import EXTRA, SHOWN
from world.session.halves import Answer, Ask, Goal, View
from world.session.tools import Tools

MOST_FITS = 8
MOST_PROGRAMS = 4_000_000  # room of the table; about 200 bytes each
RECURRENCES = 0.25  # largest share of the steps for recurrences; the table gets the rest


@dataclass
class Fit:
    """A program that fits all known terms, with its next values."""

    program: Program
    size: int
    steps: float  # average per position
    ahead: tuple[int | Failure, ...]  # values at the positions that can be asked for

    @property
    def cost(self) -> float:
        return self.size + math.log2(1 + self.steps)


def look(program: Program, view: View, tools: Tools) -> Fit:
    """Measures a program and computes how it goes on after the shown terms."""
    made = tools.evaluate(program, SHOWN + EXTRA, view.terms)
    return Fit(program, size(program), made.steps / (SHOWN + EXTRA), made.values[SHOWN:])


def search(views: Sequence[View], tools: Tools) -> tuple[dict[str, list[Fit]], dict[str, float]]:
    """All fits found for every sequence, cheapest first, and the closeness reached."""
    if not views:
        return {}, {}
    starts = [view.terms[:SHOWN] for view in views]
    rules = tools.recurrences(starts, budget=int(tools.left * RECURRENCES))
    fits: dict[str, list[Fit]] = {}
    reserve = 40 * (SHOWN + EXTRA) * len(views)  # for measuring what was found
    with tools.table(starts, budget=max(0, tools.left - reserve), most=MOST_PROGRAMS) as table:
        closeness = {view.id: reach / SHOWN for view, reach in zip(views, table.reach, strict=True)}
        for k, view in enumerate(views):
            programs = [table.program(entry) for entry in table.hits[k]] + rules[k]
            if programs and tools.left > 0:
                found = [look(program, view, tools) for program in programs]
                fits[view.id] = sorted(found, key=lambda fit: fit.cost)[:MOST_FITS]
                closeness[view.id] = 1.0
    return fits, closeness


def narrow(fits: list[Fit], view: View, ask: Ask, rng: random.Random) -> list[Fit]:
    """Asks for terms at random places while the fits disagree, and drops those that are wrong there."""
    open_places = list(range(EXTRA))
    rng.shuffle(open_places)
    while open_places and len({fit.ahead for fit in fits}) > 1:
        place = open_places.pop()
        term = ask(view.id, SHOWN + place)
        if term is None:
            break
        fits = [fit for fit in fits if fit.ahead[place] == term]
    return fits


def answer(view: View, fits: Sequence[Fit], closeness: float, by_the_way: bool = False) -> Answer:
    if not fits:
        return Answer(view.id, None, closeness=min(closeness, 0.99), by_the_way=by_the_way)
    best = fits[0]
    return Answer(view.id, best.program, best.size, best.cost, round(best.steps * (SHOWN + EXTRA)), 1.0, by_the_way)


def solve(
    goals: Sequence[View], others: Sequence[View], ask: Ask, tools: Tools, rng: random.Random | None
) -> list[Answer]:
    """Answers for all goals and for other sequences that were met on the way. ``rng`` turns questions on."""
    fits, closeness = search([*goals, *others], tools)
    given = []
    for view in goals:
        mine = fits.get(view.id, [])
        if rng is not None and len(mine) > 1:
            mine = narrow(mine, view, ask, rng)
        given.append(answer(view, mine, closeness.get(view.id, 0.0)))
    given += [answer(view, fits[view.id], 1.0, by_the_way=True) for view in others if view.id in fits]
    return given


def random_goals(views: Sequence[View], count: int, chance: float, rng: random.Random) -> list[Goal]:
    return [Goal(view.id, chance, "random") for view in rng.sample(list(views), min(count, len(views)))]
