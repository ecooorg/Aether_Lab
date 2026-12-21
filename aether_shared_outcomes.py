"""Fail-closed, provider-neutral classification for self-improvement evaluation outcomes.

This module is deliberately advisory: it normalizes evidence and grants no execution,
write, deployment, release, or promotion authority. Repository-native state machines
remain authoritative.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Iterable


class Outcome(StrEnum):
    """Canonical terminal classification shared by Aether runtimes."""

    PASSED = "passed"
    REJECTED = "rejected"
    BLOCKED = "blocked"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True, slots=True)
class OutcomeDecision:
    outcome: Outcome
    reason_code: str

    def to_dict(self) -> dict[str, str]:
        return {"outcome": self.outcome.value, "reason_code": self.reason_code}


_SUCCESS = frozenset({"passed", "completed", "accepted", "success"})
_NEGATIVE = frozenset({"failed", "rejected", "not_passed", "regression"})
_BLOCKED = frozenset({"blocked", "refused", "disabled", "unauthorized"})
_INCONCLUSIVE = frozenset({"inconclusive", "timed_out", "timeout", "unavailable", "error"})


def classify_outcome(
    status: str,
    *,
    complete: bool,
    identity_match: bool,
    authorized: bool = True,
    evaluator_error: bool = False,
    failures: Iterable[str] = (),
) -> OutcomeDecision:
    """Classify an evaluation without ever promoting missing or ambiguous evidence.

    Precedence is intentional: authorization and identity failures block first;
    evaluator/incomplete results are inconclusive; only a complete, identity-bound,
    authorized success with no failures can pass.
    """
    if not isinstance(status, str) or not status.strip():
        return OutcomeDecision(Outcome.BLOCKED, "invalid_status")
    normalized = status.strip().casefold()
    failure_list = tuple(failures)
    if any(not isinstance(item, str) or not item.strip() for item in failure_list):
        return OutcomeDecision(Outcome.BLOCKED, "invalid_failure_record")
    if not authorized:
        return OutcomeDecision(Outcome.BLOCKED, "authorization_missing")
    if not identity_match:
        return OutcomeDecision(Outcome.BLOCKED, "identity_mismatch")
    if evaluator_error or normalized in _INCONCLUSIVE:
        return OutcomeDecision(Outcome.INCONCLUSIVE, "evaluator_incomplete_or_unavailable")
    if not complete:
        return OutcomeDecision(Outcome.INCONCLUSIVE, "evaluation_incomplete")
    if normalized in _BLOCKED:
        return OutcomeDecision(Outcome.BLOCKED, "evaluation_blocked")
    if normalized in _NEGATIVE:
        return OutcomeDecision(Outcome.REJECTED, "candidate_did_not_pass")
    if normalized in _SUCCESS:
        if failure_list:
            return OutcomeDecision(Outcome.REJECTED, "success_status_contains_failures")
        return OutcomeDecision(Outcome.PASSED, "complete_evaluation_passed")
    return OutcomeDecision(Outcome.BLOCKED, "unknown_status_fail_closed")
