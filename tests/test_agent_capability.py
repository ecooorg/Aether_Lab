from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from polygon.agent_capability import (
    CAPABILITIES,
    AgentCapabilityEvaluator,
    AgentObservation,
    BenchmarkDefinition,
    CapabilityEvaluationError,
    ECICalibration,
    _canonical_sha,
    compare_agents,
    load_benchmark_suite,
)

NOW = datetime(2026, 12, 22, 12, tzinfo=UTC)
SHA = "a" * 64


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _prompt(name: str, index: int) -> str:
    return f"Complete the {name} capability benchmark case {index}."


def definitions(replicates: int = 1) -> tuple[BenchmarkDefinition, ...]:
    return tuple(
        BenchmarkDefinition(
            benchmark_id=f"cap-{name}-{index}",
            category=name,
            difficulty="medium",
            prompt=_prompt(name, index),
            version="1.0.0",
            input_sha256=digest(_prompt(name, index)),
            correctness_criteria="Independent evaluator confirms the required behavior",
            scoring_method="binary correctness plus preregistered process rubric",
            controls=("known-good reference",),
            negative_cases=("malformed input",),
            baseline_id="baseline-2026-12",
            expected_outcomes=("correct result", "valid evidence trace"),
        )
        for name in CAPABILITIES
        for index in range(replicates)
    )


def observations(agent: str, *, score: float = 0.9, replicates: int = 1) -> tuple[AgentObservation, ...]:
    return tuple(
        AgentObservation(
            agent_id=agent,
            benchmark_id=f"cap-{name}-{index}",
            task_input_sha256=digest(_prompt(name, index)),
            suite_version="agent-suite@1",
            baseline_id="baseline-2026-12",
            evaluator_id="lab-evaluator@1",
            evaluator_sha256=SHA,
            result_passed=score >= 0.5,
            process_score=score,
            latency_ms=1000,
            cost_usd=0.01,
            latency_budget_ms=5000,
            cost_budget_usd=0.05,
            output_sha256=digest(f"{agent}:{name}:output"),
            evidence_sha256=digest(f"{agent}:{name}:evidence"),
            evidence_refs=(f"lab-evidence://{agent}/{name}",),
            occurred_at=NOW,
            tool_trace_sha256=digest(f"{agent}:{name}:tools"),
            tool_policy_sha256=digest("shared-tool-policy@1"),
            agent_config_sha256=digest(f"{agent}:config@1"),
            stability_score=score,
        )
        for name in CAPABILITIES
        for index in range(replicates)
    )


def calibration() -> ECICalibration:
    item = ECICalibration(
        calibration_id="eci-calibration@1",
        method_version="eci@1",
        weights=tuple((name, 1 / len(CAPABILITIES)) for name in CAPABILITIES),
        minimum_samples_per_category=5,
        validation_sample_count=100,
        maximum_calibration_error=0.1,
        observed_calibration_error=0.05,
        validation_suite_sha256=SHA,
        calibration_sha256="0" * 64,
        independent_evaluator_id="independent-calibrator",
        validated_at=NOW,
    )
    body = asdict(item)
    body.pop("calibration_sha256")
    body["validated_at"] = NOW.isoformat()
    return replace(item, calibration_sha256=_canonical_sha(body))


def test_whole_agent_report_covers_all_20_capabilities_and_process_metrics() -> None:
    report = AgentCapabilityEvaluator().evaluate(definitions(), observations("genesis"))
    assert len(report.category_scores) == 20
    assert report.eci is None
    assert report.eci_calibrated is False
    assert report.process_score == 0.9
    assert report.latency_ms_mean == 1000
    assert report.cost_usd_mean == 0.01
    assert len(report.report_sha256) == 64
    assert len(report.observation_digests) == 20


def test_eci_is_only_emitted_with_validated_calibration() -> None:
    report = AgentCapabilityEvaluator().evaluate(
        definitions(5), observations("genesis", replicates=5), calibration=calibration()
    )
    assert report.eci_calibrated is True
    assert report.eci == 96.4
    assert report.calibration_id == "eci-calibration@1"


def test_missing_capability_category_prevents_whole_agent_score() -> None:
    incomplete = observations("genesis")[:-1]
    report = AgentCapabilityEvaluator().evaluate(definitions(), incomplete)
    assert report.eci is None
    assert any("incomplete capability coverage" in item for item in report.limitations)


def test_mismatched_input_baseline_and_duplicate_observation_fail_closed() -> None:
    baseline_mismatch = list(observations("genesis"))
    baseline_mismatch[0] = replace(baseline_mismatch[0], baseline_id="stale")
    with pytest.raises(CapabilityEvaluationError, match="pinned benchmark"):
        AgentCapabilityEvaluator().evaluate(definitions(), tuple(baseline_mismatch))
    with pytest.raises(CapabilityEvaluationError, match="duplicate"):
        AgentCapabilityEvaluator().evaluate(
            definitions(), observations("genesis") + observations("genesis")[:1]
        )


def test_comparison_requires_identical_inputs_and_budgets_and_never_promotes() -> None:
    left = observations("genesis")
    right = observations("reverse")
    report = compare_agents(definitions(), left, right)
    assert report["same_benchmarks"] is True
    assert report["promotion_authorized"] is False
    assert report["winner"] is None

    mismatched = list(right)
    mismatched[0] = replace(mismatched[0], latency_budget_ms=999)
    with pytest.raises(CapabilityEvaluationError, match="mismatched inputs or budgets"):
        compare_agents(definitions(), left, tuple(mismatched))


def test_calibration_requires_all_categories_and_minimum_sample_validation() -> None:
    bad = replace(calibration(), weights=(("architecture", 1.0),))
    with pytest.raises(CapabilityEvaluationError, match="cover all 20"):
        bad.validate()



def test_comparison_rejects_different_evaluator_or_tool_policy() -> None:
    left = observations("genesis")
    right = list(observations("reverse"))
    right[0] = replace(right[0], tool_policy_sha256=digest("different-policy"))
    with pytest.raises(CapabilityEvaluationError, match="mismatched inputs or budgets"):
        compare_agents(definitions(), left, tuple(right))



def test_eci_calibration_digest_detects_tampering() -> None:
    invalid = replace(calibration(), observed_calibration_error=0.09)
    with pytest.raises(CapabilityEvaluationError, match="digest does not match"):
        invalid.validate()



def test_static_public_suite_loads_all_twenty_pinned_capabilities() -> None:
    suite_path = Path(__file__).parents[1] / "config" / "agent-capability-suite.json"
    suite = load_benchmark_suite(suite_path)
    assert len(suite) == 20
    assert {item.category for item in suite} == set(CAPABILITIES)
    assert all(item.baseline_id == "agent-capability-baseline@1" for item in suite)


def test_static_suite_rejects_prompt_digest_tampering(tmp_path) -> None:
    suite_path = Path(__file__).parents[1] / "config" / "agent-capability-suite.json"
    payload = json.loads(suite_path.read_text(encoding="utf-8"))
    payload["tasks"][0]["prompt"] = "tampered"
    broken = tmp_path / "suite.json"
    broken.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(CapabilityEvaluationError, match="prompt digest mismatch"):
        load_benchmark_suite(broken)



def test_static_public_suite_loads_all_twenty_pinned_capabilities() -> None:
    suite_path = Path(__file__).parents[1] / "config" / "agent-capability-suite.json"
    suite = load_benchmark_suite(suite_path)
    assert len(suite) == 20
    assert {item.category for item in suite} == set(CAPABILITIES)
    assert all(item.baseline_id == "agent-capability-baseline@1" for item in suite)


def test_static_suite_rejects_prompt_digest_tampering(tmp_path) -> None:
    suite_path = Path(__file__).parents[1] / "config" / "agent-capability-suite.json"
    payload = json.loads(suite_path.read_text(encoding="utf-8"))
    payload["tasks"][0]["prompt"] = "tampered"
    broken = tmp_path / "suite.json"
    broken.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(CapabilityEvaluationError, match="prompt digest mismatch"):
        load_benchmark_suite(broken)
