"""P4 Knowing what it can: `library` that learns from exams it gives itself which sequences it can solve.

At the end of every part of life it sits an exam on practice sequences set aside, so it knows of each whether it could
solve it unseen. From the look of those sequences it learns to say this beforehand. Accumulates: what `library`
accumulates, the cases of its own exams and a small model of itself. Early sign of failure: the forecast ranks no better
than the simplicity of a sequence. Without: `library` as it is, and the forecast is simplicity alone.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from . import library
from .common import Worker, rows_of, told
from .network import look

CASES, RIDGE = 8000, 30.0


def sights(tasks: Sequence) -> np.ndarray:
    rows = rows_of(tasks)
    bits = np.array([[told(t.terms) / 100, 1.0] for t in tasks]).reshape(-1, 2)
    return np.concatenate([look(rows), bits], 1) if len(rows) else np.empty((0, 0))


def fitted(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Logistic weights with a pull towards nothing, by Newton with short steps."""
    w = np.zeros(x.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
        slope = x.T @ (p - y) + RIDGE * w
        step = np.linalg.solve((x * (p * (1 - p))[:, None]).T @ x + RIDGE * np.eye(len(w)), slope)
        w -= step * min(1.0, 3.0 / (float(np.linalg.norm(step)) + 1e-12))
        if float(np.linalg.norm(step)) < 1e-6:
            break
    return w


class Participant(library.Participant):
    def __init__(self, memory, seed, without=False, choice="own"):
        Worker.__init__(self, memory, seed, False, choice)  # `library` keeps its own mechanism in either arm
        self.off = without
        self.seen: list[list[float]] = self.stored.get("seen", [])  # look of a sequence, then whether it was solved

    def examined(self, tasks, solved):
        if self.off or not tasks:
            return
        made = np.round(sights(tasks), 3).tolist()
        self.seen = (self.seen + [[*row, int(t.id in solved)] for row, t in zip(made, tasks, strict=True)])[-CASES:]

    def forecast(self, tasks):
        model = None if self.off else self.stored.get("model")
        if not model:
            return {t.id: -told(t.terms) for t in tasks}
        value = sights(tasks) @ np.array(model)
        return {t.id: float(v) for t, v in zip(tasks, value, strict=True)}

    def keep(self):
        made = {**super().keep(), "seen": self.seen}
        if len(self.seen) >= 200:
            cases = np.array(self.seen)
            made["model"] = np.round(fitted(cases[:, :-1], cases[:, -1]), 5).tolist()
        return made
