"""Turn DSL text into a callable that runs under the interpreter's limits and records its cost."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .dsl import ExecLimits, Meter, Program, run


class Candidate:
    """Callable ``x -> value``; ``max_steps`` is the largest metered cost seen so far."""

    def __init__(self, text: str, skills: Mapping[str, Any] | None = None, limits: ExecLimits = ExecLimits()):
        self.text = text
        self.program = Program.parse(text)
        self.skills = skills
        self.limits = limits
        self.max_steps = 0

    def __call__(self, x: list[int]) -> int | list[int]:
        meter = Meter(self.limits.max_steps)
        try:
            return run(self.program, {"x": x}, skills=self.skills, limits=self.limits, meter=meter)
        finally:
            self.max_steps = max(self.max_steps, meter.steps)
