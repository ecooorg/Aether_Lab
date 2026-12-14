"""Facts with explicit epistemic status, so assumptions cannot silently become trusted knowledge."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

KINDS = ("observed", "inferred", "hypothesis", "prediction", "counterexample")
# Allowed status changes. Nothing becomes "observed" by promotion: only a direct observation is observed.
PROMOTIONS = {("hypothesis", "inferred"), ("prediction", "observed_outcome"), ("hypothesis", "counterexample"),
              ("inferred", "counterexample")}


class WorldModelError(ValueError):
    pass


@dataclass
class Fact:
    key: str
    kind: str
    value: Any
    confidence: float
    evidence: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise WorldModelError(f"unknown fact kind {self.kind}")
        if not 0.0 <= self.confidence <= 1.0:
            raise WorldModelError("confidence must be within [0, 1]")
        if self.kind in {"observed", "inferred", "counterexample"} and not self.evidence:
            raise WorldModelError(f"a {self.kind} fact needs evidence")


@dataclass
class State:
    """Relevant facts at a given point of a run."""

    facts: dict[str, Fact] = field(default_factory=dict)

    def put(self, fact: Fact) -> None:
        current = self.facts.get(fact.key)
        if current is not None and current.kind != fact.kind and (current.kind, fact.kind) not in PROMOTIONS:
            raise WorldModelError(f"illegal status change {current.kind} -> {fact.kind} for {fact.key}")
        self.facts[fact.key] = fact

    def of_kind(self, kind: str) -> list[Fact]:
        return [fact for _, fact in sorted(self.facts.items()) if fact.kind == kind]

    def to_dict(self) -> dict[str, Any]:
        return {key: asdict(value) for key, value in sorted(self.facts.items())}

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "State":
        state = State()
        for key, value in data.items():
            state.facts[key] = Fact(**value)
        return state
