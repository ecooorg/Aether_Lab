from __future__ import annotations

import pytest

from polygon.self_improvement_outcomes import Outcome, classify_outcome


@pytest.mark.parametrize(
    ("kwargs", "expected", "reason"),
    [
        (
            {"status": "passed", "complete": True, "identity_match": True},
            Outcome.PASSED,
            "complete_evaluation_passed",
        ),
        (
            {"status": "passed", "complete": False, "identity_match": True},
            Outcome.INCONCLUSIVE,
            "evaluation_incomplete",
        ),
        (
            {"status": "passed", "complete": True, "identity_match": False},
            Outcome.BLOCKED,
            "identity_mismatch",
        ),
        (
            {"status": "passed", "complete": True, "identity_match": True, "authorized": False},
            Outcome.BLOCKED,
            "authorization_missing",
        ),
        (
            {"status": "passed", "complete": True, "identity_match": True, "failures": ("test_x",)},
            Outcome.REJECTED,
            "success_status_contains_failures",
        ),
        (
            {"status": "rejected", "complete": True, "identity_match": True},
            Outcome.REJECTED,
            "candidate_did_not_pass",
        ),
        (
            {"status": "failed", "complete": True, "identity_match": True},
            Outcome.INCONCLUSIVE,
            "evaluator_incomplete_or_unavailable",
        ),
        (
            {"status": "timed_out", "complete": True, "identity_match": True},
            Outcome.INCONCLUSIVE,
            "evaluator_incomplete_or_unavailable",
        ),
        (
            {"status": "passed", "complete": True, "identity_match": True, "evaluator_error": True},
            Outcome.INCONCLUSIVE,
            "evaluator_incomplete_or_unavailable",
        ),
        (
            {"status": "refused", "complete": True, "identity_match": True},
            Outcome.BLOCKED,
            "evaluation_blocked",
        ),
        (
            {"status": "mystery", "complete": True, "identity_match": True},
            Outcome.BLOCKED,
            "unknown_status_fail_closed",
        ),
    ],
)
def test_classification_is_fail_closed(kwargs, expected, reason):
    decision = classify_outcome(**kwargs)
    assert decision.outcome is expected
    assert decision.reason_code == reason


def test_invalid_failure_record_cannot_pass():
    decision = classify_outcome(
        "passed", complete=True, identity_match=True, failures=("",)
    )
    assert decision.outcome is Outcome.BLOCKED
    assert decision.reason_code == "invalid_failure_record"


def test_invalid_control_flag_cannot_pass():
    decision = classify_outcome(
        "passed", complete="yes", identity_match=True
    )
    assert decision.outcome is Outcome.BLOCKED
    assert decision.reason_code == "invalid_control_flag"


def test_decision_serialization_is_stable():
    decision = classify_outcome("passed", complete=True, identity_match=True)
    assert decision.to_dict() == {
        "outcome": "passed",
        "reason_code": "complete_evaluation_passed",
    }
