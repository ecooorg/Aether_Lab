"""What a chain may use. Every calculation goes through here and is paid from the chain's step budget."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from world.language import Outcome, Program, engine


@dataclass
class Meter:
    """Steps of one session, by chain."""

    budget: int
    used: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.used.values())

    @property
    def left(self) -> int:
        return max(0, self.budget - self.total)


class Tools:
    """The calculating tools of one chain, with a limit of its own."""

    def __init__(self, meter: Meter, chain: str, limit: int) -> None:
        self._meter, self._chain = meter, chain
        self.limit = min(limit, meter.left)
        self.spent = 0

    @property
    def left(self) -> int:
        return max(0, self.limit - self.spent)

    def pay(self, steps: int) -> None:
        self.spent += steps
        self._meter.used[self._chain] = self._meter.used.get(self._chain, 0) + steps

    def table(
        self, starts: Sequence[Sequence[int]] = (), *, budget: int | None = None, **settings: Any
    ) -> engine.Table:
        made = engine.Table(starts, budget=self.left if budget is None else min(budget, self.left), **settings)
        self.pay(made.steps)
        return made

    def recurrences(
        self, starts: Sequence[Sequence[int]], *, budget: int | None = None, **settings: Any
    ) -> list[list[Program]]:
        limit = self.left if budget is None else min(budget, self.left)
        found, steps = engine.recurrences(starts, budget=limit, **settings)
        self.pay(steps)
        return found

    def longer_recurrences(
        self, starts: Sequence[Sequence[int]], *, budget: int | None = None, **settings: Any
    ) -> list[list[Program]]:
        limit = self.left if budget is None else min(budget, self.left)
        found, steps = engine.longer_recurrences(starts, budget=limit, **settings)
        self.pay(steps)
        return found

    def polynomial_recurrences(
        self, starts: Sequence[Sequence[int]], *, budget: int | None = None, **settings: Any
    ) -> list[list[Program]]:
        limit = self.left if budget is None else min(budget, self.left)
        found, steps = engine.polynomial_recurrences(starts, budget=limit, **settings)
        self.pay(steps)
        return found

    def simplify(
        self, table: engine.Table, starts: Sequence[Sequence[int]], operands: Sequence[Program],
        plans: Sequence[engine.Plan], *, prices: Sequence[int], budget: int | None = None, keep: int = 8,
    ) -> tuple[list[list[engine.Found]], list[int]]:
        limit = self.left if budget is None else min(budget, self.left)
        found, tried, steps = engine.simplify(table, starts, operands, plans, prices=prices, budget=limit, keep=keep)
        self.pay(steps)
        return found, tried

    def meet(
        self, starts: Sequence[Sequence[int]], library: engine.Pieces, small: engine.Pieces, *,
        budget: int | None = None, keep: int = 8, extra: engine.Pieces | None = None,
        chosen: Sequence[tuple[int, int, int]] = (),
    ) -> list[list[Program]]:
        limit = self.left if budget is None else min(budget, self.left)
        found, steps = engine.meet(starts, library, small, budget=limit, keep=keep, extra=extra, chosen=chosen)
        self.pay(steps)
        return found

    def score(
        self, net: engine.Net, names: Sequence[Sequence[int]], numbers: Sequence[Sequence[float]],
    ) -> list[float] | None:
        """A network's output for every row, paid per multiply-add; None when the budget does not reach."""
        most = max((len(row) for row in names), default=0)
        if -(-net.madds(len(names), most) // engine.MADDS_PER_STEP) > self.left:
            return None
        out, steps = engine.score(net, names, numbers)
        self.pay(steps)
        return out

    def best_pairs(self, first: Sequence[float], second: Sequence[float], keep: int) -> list[tuple[int, int]]:
        """The pairs with the largest sums, largest first; one step for every pair kept."""
        made = engine.best_pairs(first, second, min(keep, self.left))
        self.pay(len(made))
        return made

    def evaluate(
        self, program: Program, count: int, terms: Sequence[int] = (), pieces: Mapping[str, Program] | None = None
    ) -> Outcome:
        made = engine.evaluate(program, count, terms, dict(pieces or {}))
        self.pay(made.steps)
        return made
