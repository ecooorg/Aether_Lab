"""Explicit limits of a run and a budget that stops it cleanly."""

from __future__ import annotations

import time
from dataclasses import dataclass, field


class LimitReached(Exception):
    """A run limit was reached; the caller saves state and stops."""


@dataclass(frozen=True)
class Limits:
    max_actions: int = 3
    wall_seconds: float = 240.0
    max_candidates: int = 60_000
    max_oracle_queries: int = 600
    max_iterations: int = 12
    max_steps_per_eval: int = 20_000


@dataclass
class Budget:
    limits: Limits
    started: float = field(default_factory=time.monotonic)
    actions: int = 0
    candidates: int = 0
    oracle_queries: int = 0

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def check_time(self) -> None:
        if self.elapsed() > self.limits.wall_seconds:
            raise LimitReached("wall-clock limit")

    def spend_action(self) -> None:
        if self.actions >= self.limits.max_actions:
            raise LimitReached("action limit")
        self.actions += 1

    def spend_candidates(self, count: int = 1) -> None:
        if self.candidates + count > self.limits.max_candidates:
            raise LimitReached("candidate limit")  # the refused candidate is not counted, so totals never exceed the limit
        self.candidates += count

    def spend_queries(self, count: int = 1) -> None:
        self.oracle_queries += count
        if self.oracle_queries > self.limits.max_oracle_queries:
            raise LimitReached("oracle query limit")

    def remaining_candidates(self) -> int:
        return self.limits.max_candidates - self.candidates

    def remaining_queries(self) -> int:
        return self.limits.max_oracle_queries - self.oracle_queries

    def charge(self, candidates: int, queries: int) -> None:
        """Add the spending of a finished sub-run to this (cycle-wide) budget. Never raises: the next ``check_totals`` does."""
        self.candidates += candidates
        self.oracle_queries += queries

    def check_totals(self) -> None:
        """Stop the cycle cleanly when the cycle-wide candidate or oracle-query budget is used up."""
        if self.candidates >= self.limits.max_candidates:
            raise LimitReached("candidate limit")
        if self.oracle_queries >= self.limits.max_oracle_queries:
            raise LimitReached("oracle query limit")
