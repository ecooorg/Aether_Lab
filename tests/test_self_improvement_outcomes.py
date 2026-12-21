from __future__ import annotations

import pytest

from polygon.self_improvement_outcomes import Outcome, classify_outcome


@pytest.mark.parametrize(
    ("kwargs", "expected", "reason"),
    [
        (
            {"status": "passed", "complete": True, "identity_match": True, "authorized": True},
            Outcome.PASSED,
            "complete_evaluation_passed",
        ),
        (
            {"status": "passed", "complete": False, "identity_match": True, "authorized": True},
            Outcome.INCONCLUSIVE,
            "evaluation_incomplete",
        ),
        (
            {"status": "passed", "complete": True, "identity_match": False, "authorized": True},
            Outcome.BLOCKED,
            "identity_mismatch",
        ),
        (
            {"status": "passed", "complete": True, "identity_match": True, "authorized": False},
            Outcome.BLOCKED,
            "authorization_missing",
        ),
        (
            {
                "status": "passed", "complete": True, "identity_match": True,
                "authorized": True, "failures": ("test_x",),
            },
            Outcome.REJECTED,
            "success_status_contains_failures",
        ),
        (
            {"status": "rejected", "complete": True, "identity_match": True, "authorized": True},
            Outcome.REJECTED,
            "candidate_did_not_pass",
        ),
        (
            {"status": "failed", "complete": True, "identity_match": True, "authorized": True},
            Outcome.INCONCLUSIVE,
            "evaluator_incomplete_or_unavailable",
        ),
        (
            {"status": "timed_out", "complete": True, "identity_match": True, "authorized": True},
            Outcome.INCONCLUSIVE,
            "evaluator_incomplete_or_unavailable",
        ),
        (
            {
                "status": "passed", "complete": True, "identity_match": True,
                "authorized": True, "evaluator_error": True,
            },
            Outcome.INCONCLUSIVE,
            "evaluator_incomplete_or_unavailable",
        ),
        (
            {"status": "refused", "complete": True, "identity_match": True, "authorized": True},
            Outcome.BLOCKED,
            "evaluation_blocked",
        ),
        (
            {"status": "mystery", "complete": True, "identity_match": True, "authorized": True},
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
        "passed", complete=True, identity_match=True, authorized=True, failures=("",)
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
    decision = classify_outcome("passed", complete=True, identity_match=True, authorized=True)
    assert decision.to_dict() == {
        "outcome": "passed",
        "reason_code": "complete_evaluation_passed",
    }


def test_accepted_evidence_must_satisfy_shared_outcome_contract():
    import pytest

    from polygon.evidence import EvidenceError, record_id, validate

    record = {
        "schema": "lab-evidence@1",
        "kind": "candidate_evaluation",
        "created_at": "2026-12-21T00:00:00Z",
        "task": {"id": "task-1"},
        "candidate": {"sha256": "a" * 64},
        "project": {"id": "project-1"},
        "generator": {"kind": "test"},
        "evaluator": {"name": "test", "version": "1"},
        "verdict": "accepted",
        "reasons": ["hidden_case_failed"],
        "novel": False,
        "prev": "0" * 64,
    }
    record["id"] = record_id(record)
    with pytest.raises(EvidenceError, match="shared fail-closed"):
        validate(record)


def test_packaged_classifier_matches_four_repo_canonical_source():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    manifest = json.loads(
        (root / "docs" / "SELF_IMPROVEMENT_SYNC.json").read_text(encoding="utf-8")
    )
    contract = manifest["shared_code_contracts"][0]
    canonical = root / contract["canonical_path"]
    runtime = root / contract["runtime_paths"]["ecooorg/Aether_Lab"]
    assert canonical.is_file()
    assert runtime.is_file()
    assert runtime.read_bytes() == canonical.read_bytes()

def test_native_evolution_gate_statuses_are_normalized():
    assert classify_outcome(
        "rejected_by_critic", complete=True, identity_match=True, authorized=True
    ).outcome is Outcome.REJECTED
    assert classify_outcome(
        "disabled_by_default", complete=True, identity_match=True, authorized=True
    ).outcome is Outcome.BLOCKED

def test_explicit_refusal_remains_blocked_when_evaluation_is_incomplete():
    decision = classify_outcome(
        "refused", complete=False, identity_match=True, authorized=True
    )
    assert decision.outcome is Outcome.BLOCKED


def test_string_is_not_accepted_as_a_failure_sequence():
    decision = classify_outcome(
        "passed", complete=True, identity_match=True, authorized=True, failures="not-a-list"
    )
    assert decision.outcome is Outcome.BLOCKED
    assert decision.reason_code == "invalid_failure_record"

def test_missing_authorization_never_defaults_to_pass():
    decision = classify_outcome(
        "passed", complete=True, identity_match=True
    )
    assert decision.outcome is Outcome.BLOCKED
    assert decision.reason_code == "authorization_missing"
