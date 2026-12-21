"""The skill record: a verified procedure together with its scope and evidence."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any

SKILL_ID = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
STATUSES = ("verified", "hypothesis", "rejected")


@dataclass
class Skill:
    skill_id: str
    version: int
    program: str  # canonical DSL text over the variable x
    input_types: list[str]
    output_type: str
    task_family: str
    task_name: str
    preconditions: dict[str, Any]
    postconditions: list[str]
    limitations: list[str]
    training_examples: list[dict[str, Any]]
    holdout: dict[str, Any]
    counterexamples: list[dict[str, Any]]
    status: str
    evidence: dict[str, Any]
    cost: dict[str, Any]
    depends_on: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Skill":
        return Skill(**data)

    def digest(self) -> str:
        canonical = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode()).hexdigest()
