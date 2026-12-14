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

    def _pooled(self, task: str, action: str, family: str | None) -> Beta:
        """Outcomes of the same kind and budget tier on OTHER tasks (one family, or every family), from the stored counts.

        Action keys name their task (``learn:<task>:<tier>``), so a new task never matched a stored cell and every first
        prediction was 0.5 (Brier 0.25 on the ledger's 154 records at seq 23). Pooling by ``<kind>:<tier>`` is computed
        here, so the stored history is unchanged and old ledgers gain the prior without a migration.
        """
        parts = action.split(":")

        def same(other: str) -> bool:
            if len(parts) != 3:  # an action key without a task part pools by the key itself
                return other == action
            bits = other.split(":")
            return len(bits) == 3 and bits[0] == parts[0] and bits[2] == parts[2] and bits[1] != task

        successes = failures = 0.0
        for key, cells in self.counts.items():
            if not key.startswith("family:") or (family is not None and key != "family:" + family):
                continue
            for other, (won, lost) in cells.items():
                if same(other):
                    successes, failures = successes + won, failures + lost
        return Beta(successes, failures)

    def predict(self, task: str, family: str, action: str) -> Prediction:
        # Hierarchy: same kind and tier over every family -> the task's family -> the task itself; each level is a prior
        # worth PRIOR_STRENGTH pseudo-observations for the next one (the top level starts from Beta(1, 1)).
        prior = self._pooled(task, action, None).mean
        task_beta = self._beta("task:" + task, action)
        for beta in (self._pooled(task, action, family), task_beta):
            prior = (beta.successes + PRIOR_STRENGTH * prior) / (beta.count + PRIOR_STRENGTH)
        variance = prior * (1.0 - prior) / (task_beta.count + PRIOR_STRENGTH + 1.0)
        return Prediction(task, action, prior, variance, task_beta.count)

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
