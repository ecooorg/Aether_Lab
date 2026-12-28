"""One module for each participant, with a class ``Participant``; ``Base`` says what it has to offer."""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from pathlib import Path


class Base:
    """``without`` True switches the main mechanism off, everything else unchanged.

    ``choice`` "chance" replaces every choice of the participant's own (what to study next) by a draw.
    """

    def __init__(self, memory: Path | None, seed: int, without: bool = False, choice: str = "own") -> None:
        self.memory, self.seed, self.without, self.choice = memory, seed, without, choice
        self.rng = random.Random(f"participant:{seed}")

    def pick(self, options: Sequence, worth: Sequence[float]):
        """A choice of the participant's own: the option it values most, or any when chance decides."""
        if self.choice == "chance":
            return self.rng.choice(options)
        return (
            max(zip(worth, range(len(options)), strict=True))[1]
            if isinstance(options, range)
            else options[max(range(len(options)), key=lambda k: worth[k])]
        )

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
