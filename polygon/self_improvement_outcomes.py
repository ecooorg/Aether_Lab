"""Fail-closed, provider-neutral classification for self-improvement evaluation outcomes.

This module normalizes evidence only. It grants no execution, write, deployment,
release, or promotion authority. Repository-native state machines remain authoritative.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum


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
_NEGATIVE = frozenset({"rejected", "not_passed", "regression"})
_BLOCKED = frozenset({
    "blocked", "refused", "disabled", "unauthorized",
    "disabled_by_default", "test_evolution_disabled",
})
_INCONCLUSIVE = frozenset(
    {"failed", "inconclusive", "timed_out", "timeout", "unavailable", "error"}
)


def classify_outcome(
    status: str,
    *,
    complete: bool,
    identity_match: bool,
    authorized: bool = False,
    evaluator_error: bool = False,
    failures: Iterable[str] = (),
) -> OutcomeDecision:
    """Classify an evaluation without ever promoting missing or ambiguous evidence.

    Authorization and identity failures block first. Evaluator/incomplete results
    are inconclusive. Only a complete, identity-bound, authorized success with no
    failures can pass. Generic failed is inconclusive because it may describe
    evaluator infrastructure rather than a candidate defect.
    """
    if not isinstance(status, str) or not status.strip():
        return OutcomeDecision(Outcome.BLOCKED, "invalid_status")
    control_flags = (complete, identity_match, authorized, evaluator_error)
    if any(type(flag) is not bool for flag in control_flags):
        return OutcomeDecision(Outcome.BLOCKED, "invalid_control_flag")
    if isinstance(failures, (str, bytes)):
        return OutcomeDecision(Outcome.BLOCKED, "invalid_failure_record")
    try:
        failure_list = tuple(failures)
    except TypeError:
        return OutcomeDecision(Outcome.BLOCKED, "invalid_failure_record")
    if any(not isinstance(item, str) or not item.strip() for item in failure_list):
        return OutcomeDecision(Outcome.BLOCKED, "invalid_failure_record")
    normalized = status.strip().casefold()
    if not authorized:
        return OutcomeDecision(Outcome.BLOCKED, "authorization_missing")
    if not identity_match:
        return OutcomeDecision(Outcome.BLOCKED, "identity_mismatch")
    if normalized in _BLOCKED:
        return OutcomeDecision(Outcome.BLOCKED, "evaluation_blocked")
    if evaluator_error or normalized in _INCONCLUSIVE:
        return OutcomeDecision(Outcome.INCONCLUSIVE, "evaluator_incomplete_or_unavailable")
    if not complete:
        return OutcomeDecision(Outcome.INCONCLUSIVE, "evaluation_incomplete")
    if normalized in _NEGATIVE or normalized.startswith("rejected_"):
        return OutcomeDecision(Outcome.REJECTED, "candidate_did_not_pass")
    if normalized in _SUCCESS:
        if failure_list:
            return OutcomeDecision(Outcome.REJECTED, "success_status_contains_failures")
        return OutcomeDecision(Outcome.PASSED, "complete_evaluation_passed")
    return OutcomeDecision(Outcome.BLOCKED, "unknown_status_fail_closed")
