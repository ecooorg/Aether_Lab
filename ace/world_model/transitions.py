"""Empirical transition statistics and prediction records.

``P(outcome | context, action)`` is estimated from counts with a hierarchical prior: the task's own record
refines the family's record, which refines an uninformative Beta(1, 1).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .uncertainty import Beta, brier, calibration_table

PRIOR_STRENGTH = 2.0


@dataclass
class Prediction:
    context: str
    action: str
    p_success: float
    variance: float
    observations: float


@dataclass
class Transitions:
    counts: dict[str, dict[str, list[float]]] = field(default_factory=dict)  # key -> action -> [successes, failures]
    records: list[dict[str, Any]] = field(default_factory=list)  # prediction records with their outcomes

    def _beta(self, key: str, action: str) -> Beta:
        successes, failures = self.counts.get(key, {}).get(action, [0.0, 0.0])
        return Beta(successes, failures)

    def predict(self, task: str, family: str, action: str) -> Prediction:
        family_beta = self._beta("family:" + family, action)
        task_beta = self._beta("task:" + task, action)
        # The family's mean acts as a prior worth PRIOR_STRENGTH pseudo-observations.
        prior = family_beta.mean
        blended = Beta(task_beta.successes + PRIOR_STRENGTH * prior, task_beta.failures + PRIOR_STRENGTH * (1.0 - prior))
        return Prediction(task, action, blended.mean, blended.variance, task_beta.count)

    def observe(self, task: str, family: str, action: str, success: bool, predicted: float | None = None) -> None:
        for key in ("task:" + task, "family:" + family):
            cell = self.counts.setdefault(key, {}).setdefault(action, [0.0, 0.0])
            cell[0 if success else 1] += 1.0
        if predicted is not None:
            self.records.append({"task": task, "action": action, "predicted": predicted, "success": success,
                                 "error": abs(predicted - (1.0 if success else 0.0))})

    def pairs(self) -> list[tuple[float, bool]]:
        return [(r["predicted"], r["success"]) for r in self.records]

    def calibration(self) -> dict[str, Any]:
        pairs = self.pairs()
        return {"count": len(pairs), "brier": brier(pairs), "table": calibration_table(pairs)}

    def to_dict(self) -> dict[str, Any]:
        return {"counts": self.counts, "records": self.records}

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Transitions":
        return Transitions(counts={k: {a: list(v) for a, v in cell.items()} for k, cell in data.get("counts", {}).items()},
                           records=list(data.get("records", [])))
