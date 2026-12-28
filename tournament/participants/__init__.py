"""One module for each participant, with a class ``Participant``; ``Base`` says what it has to offer."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path


class Base:
    """``without`` True switches the main mechanism off, everything else unchanged."""

    def __init__(self, memory: Path | None, seed: int, without: bool = False) -> None:
        self.memory, self.seed, self.without = memory, seed, without

    def live(self, world, clock) -> None:
        """Learn on ``world.tasks`` until ``clock.left`` is used up."""

    def solve(self, world, clock) -> Mapping[str, tuple[str, bool]]:
        """Task -> (program, sure) for as many of ``world.tasks`` as possible within ``clock.left``."""
        return {}

    def save(self, folder: Path) -> None:
        """Everything that shall last, at most 20 MiB."""

    def ideas(self) -> list[str]:
        """Up to 200 programs the participant holds to be worth something by themselves."""
        return []
