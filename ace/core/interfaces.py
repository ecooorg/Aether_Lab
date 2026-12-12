"""Stable interfaces between the components of the cognitive cycle."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol

from benchmarks.task_families import Task


class Learner(Protocol):
    def learn(self, task: Task, skills: Mapping[str, Any], budget_candidates: int) -> Any: ...


class Verifier(Protocol):
    def verify(self, program: str, task: Task, skills: Mapping[str, Any]) -> Any: ...


class Planner(Protocol):
    def next_action(self, goals: list[Any], world: Any, verified: set[str]) -> Any: ...


class Memory(Protocol):
    def head(self) -> dict[str, Any]: ...

    def load_world_model(self) -> dict[str, Any] | None: ...
