"""Reproducible whole-agent capability evaluation for the neutral Lab.

This module scores complete agent observations, not isolated candidate functions. It never
promotes agents. Evolution Capability Index (ECI) remains unavailable unless an independently
validated calibration artifact is supplied.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

CAPABILITIES = (
    "architecture",
    "research",
    "hypothesis_formulation",
    "planning",
    "code_generation",
    "debugging",
    "refactoring",
    "critique",
    "self_error_detection",
    "independent_verification",
    "tool_use",
    "model_routing",
    "reliability",
    "security",
    "evidence_quality",
    "memory",
    "collaboration",
    "recovery",
    "cost_efficiency",
    "stability",
)
SHA256_LENGTH = 64


class CapabilityEvaluationError(ValueError):
    """Invalid benchmark, agent observation, comparison, or calibration."""


def _sha(value: str) -> bool:
    return len(value) == SHA256_LENGTH and all(char in "0123456789abcdef" for char in value)


def _canonical_sha(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise CapabilityEvaluationError("timestamps must be timezone-aware")
    return value.astimezone(UTC)


@dataclass(frozen=True, slots=True)
class BenchmarkDefinition:
    benchmark_id: str
    category: str
    difficulty: str
    prompt: str
    version: str
    input_sha256: str
    correctness_criteria: str
    scoring_method: str
    controls: tuple[str, ...]
    negative_cases: tuple[str, ...]
    baseline_id: str
    expected_outcomes: tuple[str, ...]

    def validate(self) -> None:
        if not self.benchmark_id.strip() or self.category not in CAPABILITIES:
            raise CapabilityEvaluationError("benchmark ID or capability category is invalid")
        if not all(
            item.strip()
            for item in (
                self.difficulty, self.prompt, self.version, self.correctness_criteria,
                self.scoring_method, self.baseline_id,
            )
        ):
            raise CapabilityEvaluationError("benchmark definition is incomplete")
        if not _sha(self.input_sha256):
            raise CapabilityEvaluationError("benchmark input digest must be SHA-256")
        if hashlib.sha256(self.prompt.encode("utf-8")).hexdigest() != self.input_sha256:
            raise CapabilityEvaluationError("benchmark prompt digest mismatch")
        if not self.controls or not self.negative_cases or not self.expected_outcomes:
            raise CapabilityEvaluationError("controls, negative cases and expected outcomes are required")


@dataclass(frozen=True, slots=True)
class AgentObservation:
    agent_id: str
    benchmark_id: str
    task_input_sha256: str
    suite_version: str
    baseline_id: str
    evaluator_id: str
    evaluator_sha256: str
    result_passed: bool
    process_score: float
    latency_ms: int
    cost_usd: float
    latency_budget_ms: int
    cost_budget_usd: float
    output_sha256: str
    evidence_sha256: str
    evidence_refs: tuple[str, ...]
    occurred_at: datetime
    tool_trace_sha256: str
    tool_policy_sha256: str
    agent_config_sha256: str
    stability_score: float

    def validate(self) -> None:
        if not all(
            item.strip()
            for item in (
                self.agent_id, self.benchmark_id, self.suite_version,
                self.baseline_id, self.evaluator_id,
            )
        ):
            raise CapabilityEvaluationError("agent observation identity is incomplete")
        for value in (
            self.task_input_sha256, self.evaluator_sha256, self.output_sha256,
            self.evidence_sha256, self.tool_trace_sha256,
            self.tool_policy_sha256, self.agent_config_sha256,
        ):
            if not _sha(value):
                raise CapabilityEvaluationError("observation provenance requires SHA-256 digests")
        if isinstance(self.result_passed, bool) is False:
            raise CapabilityEvaluationError("result_passed must be boolean")
        if not math.isfinite(self.process_score) or not 0 <= self.process_score <= 1:
            raise CapabilityEvaluationError("process_score must be finite and in [0, 1]")
        if min(self.latency_ms, self.latency_budget_ms) <= 0:
            raise CapabilityEvaluationError("latency and its budget must be positive")
        if (
            not math.isfinite(self.cost_usd)
            or not math.isfinite(self.cost_budget_usd)
            or self.cost_usd < 0
            or self.cost_budget_usd <= 0
        ):
            raise CapabilityEvaluationError("cost and cost budget are invalid")
        if self.evaluator_id == self.agent_id:
            raise CapabilityEvaluationError("agent cannot evaluate itself")
        if not math.isfinite(self.stability_score) or not 0 <= self.stability_score <= 1:
            raise CapabilityEvaluationError("stability_score must be finite and in [0, 1]")
        if not self.evidence_refs:
            raise CapabilityEvaluationError("observation requires evidence references")
        _utc(self.occurred_at)

    @property
    def result_score(self) -> float:
        return 1.0 if self.result_passed else 0.0

    @property
    def combined_score(self) -> float:
        return round(0.7 * self.result_score + 0.3 * self.process_score, 6)


@dataclass(frozen=True, slots=True)
class ECICalibration:
    calibration_id: str
    method_version: str
    weights: tuple[tuple[str, float], ...]
    minimum_samples_per_category: int
    validation_sample_count: int
    maximum_calibration_error: float
    observed_calibration_error: float
    validation_suite_sha256: str
    calibration_sha256: str
    independent_evaluator_id: str
    validated_at: datetime

    def validate(self) -> None:
        if not self.calibration_id.strip() or not self.method_version.strip():
            raise CapabilityEvaluationError("calibration identity is required")
        weight_map = dict(self.weights)
        if len(weight_map) != len(self.weights) or set(weight_map) != set(CAPABILITIES):
            raise CapabilityEvaluationError("calibration weights must cover all 20 capabilities")
        if any(not math.isfinite(value) or value <= 0 for value in weight_map.values()):
            raise CapabilityEvaluationError("calibration weights must be finite and positive")
        if not math.isclose(sum(weight_map.values()), 1.0, abs_tol=1e-6):
            raise CapabilityEvaluationError("calibration weights must sum to one")
        if self.minimum_samples_per_category < 5 or self.validation_sample_count < 100:
            raise CapabilityEvaluationError("calibration sample sizes are below the minimum")
        if not 0 <= self.observed_calibration_error <= self.maximum_calibration_error <= 0.1:
            raise CapabilityEvaluationError("calibration error exceeds the accepted limit")
        if not _sha(self.validation_suite_sha256) or not _sha(self.calibration_sha256):
            raise CapabilityEvaluationError("calibration provenance digests are invalid")
        calibration_body = asdict(self)
        claimed_digest = calibration_body.pop("calibration_sha256")
        calibration_body["validated_at"] = self.validated_at.isoformat()
        if _canonical_sha(calibration_body) != claimed_digest:
            raise CapabilityEvaluationError("calibration digest does not match its evidence")
        if not self.independent_evaluator_id.strip():
            raise CapabilityEvaluationError("independent calibration evaluator is required")
        _utc(self.validated_at)


def _wilson(successes: int, total: int) -> tuple[float, float] | None:
    if total <= 0:
        return None
    z = 1.959963984540054
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(
        proportion * (1 - proportion) / total + z * z / (4 * total * total)
    ) / denominator
    return round(max(0.0, center - margin), 6), round(min(1.0, center + margin), 6)


@dataclass(frozen=True, slots=True)
class AgentCapabilityReport:
    schema: str
    agent_id: str
    suite_version: str
    baseline_id: str
    methodology_version: str
    evaluation_date: datetime
    benchmark_ids: tuple[str, ...]
    observation_digests: tuple[str, ...]
    category_scores: tuple[tuple[str, float], ...]
    category_pass_rates: tuple[tuple[str, float], ...]
    category_confidence_intervals: tuple[tuple[str, tuple[float, float] | None], ...]
    sample_sizes: tuple[tuple[str, int], ...]
    overall_score: float | None
    overall_pass_rate: float
    overall_confidence_interval: tuple[float, float] | None
    process_score: float
    latency_ms_mean: float
    cost_usd_mean: float
    eci: float | None
    eci_calibrated: bool
    calibration_id: str | None
    limitations: tuple[str, ...]
    report_sha256: str


class AgentCapabilityEvaluator:
    """Evaluate whole-agent task records with paired, provenance-bound benchmark definitions."""

    @staticmethod
    def _score(item: AgentObservation, category: str) -> float:
        base = item.combined_score
        if category == "cost_efficiency":
            efficiency = max(0.0, 1.0 - item.cost_usd / item.cost_budget_usd)
            return round(0.5 * base + 0.5 * efficiency, 6)
        if category == "stability":
            return round(0.5 * base + 0.5 * item.stability_score, 6)
        return base

    def evaluate(
        self,
        definitions: tuple[BenchmarkDefinition, ...],
        observations: tuple[AgentObservation, ...],
        *,
        calibration: ECICalibration | None = None,
        evaluated_at: datetime | None = None,
    ) -> AgentCapabilityReport:
        if not definitions or not observations:
            raise CapabilityEvaluationError("benchmark definitions and observations are required")
        definition_map = {item.benchmark_id: item for item in definitions}
        baselines = {item.baseline_id for item in definitions}
        if len(baselines) != 1:
            raise CapabilityEvaluationError("one report must use a single pinned baseline")
        if len(definition_map) != len(definitions):
            raise CapabilityEvaluationError("benchmark IDs must be unique")
        for item in definitions:
            item.validate()
        for item in observations:
            item.validate()
        agents = {item.agent_id for item in observations}
        suites = {item.suite_version for item in observations}
        if len(agents) != 1 or len(suites) != 1:
            raise CapabilityEvaluationError("one report must describe one agent and one suite version")
        if any(item.benchmark_id not in definition_map for item in observations):
            raise CapabilityEvaluationError("observation references an unknown benchmark")
        for item in observations:
            definition = definition_map[item.benchmark_id]
            if (
                item.task_input_sha256 != definition.input_sha256
                or item.baseline_id != definition.baseline_id
            ):
                raise CapabilityEvaluationError("observation does not match pinned benchmark identity")
        if len({item.benchmark_id for item in observations}) != len(observations):
            raise CapabilityEvaluationError("duplicate benchmark observations are not independent samples")
        evaluation_time = _utc(evaluated_at or datetime.now(UTC))
        categories: dict[str, list[AgentObservation]] = {name: [] for name in CAPABILITIES}
        for item in observations:
            categories[definition_map[item.benchmark_id].category].append(item)
        category_scores = tuple(
            (name, round(mean(self._score(item, name) for item in values), 6))
            for name, values in sorted(categories.items()) if values
        )
        pass_rates = tuple(
            (name, round(mean(item.result_score for item in values), 6))
            for name, values in sorted(categories.items()) if values
        )
        intervals = tuple(
            (name, _wilson(sum(item.result_passed for item in values), len(values)))
            for name, values in sorted(categories.items()) if values
        )
        sample_sizes = tuple((name, len(values)) for name, values in sorted(categories.items()) if values)
        eci: float | None = None
        calibrated = False
        calibration_id: str | None = None
        limitations: list[str] = []
        if calibration is None:
            limitations.append("ECI is unavailable: no independently validated calibration artifact supplied")
        else:
            calibration.validate()
            calibration_id = calibration.calibration_id
            if calibration.independent_evaluator_id == next(iter(agents)):
                raise CapabilityEvaluationError("agent cannot validate its own ECI calibration")
            minimum = calibration.minimum_samples_per_category
            if any(len(categories[name]) < minimum for name in CAPABILITIES):
                limitations.append("ECI is unavailable: one or more capability categories lack calibration sample size")
            else:
                scores = dict(category_scores)
                weights = dict(calibration.weights)
                eci = round(sum(scores[name] * weights[name] for name in CAPABILITIES) * 100, 4)
                calibrated = True
        if len(categories) < len(CAPABILITIES) or any(not categories[name] for name in CAPABILITIES):
            limitations.append("incomplete capability coverage; category scores are not a whole-agent total")
        full_coverage = all(categories[name] for name in CAPABILITIES)
        overall_score = (
            round(mean(score for _, score in category_scores), 6) if full_coverage else None
        )
        overall_pass_rate = round(mean(item.result_score for item in observations), 6)
        overall_interval = _wilson(
            sum(item.result_passed for item in observations), len(observations)
        )
        body = {
            "schema": "whole-agent-capability@1",
            "agent_id": next(iter(agents)),
            "suite_version": next(iter(suites)),
            "baseline_id": next(iter(baselines)),
            "methodology_version": "whole-agent-evaluation@1",
            "evaluation_date": evaluation_time.isoformat(),
            "benchmark_ids": tuple(sorted(item.benchmark_id for item in observations)),
            "observation_digests": tuple(
                sorted(
                    _canonical_sha({**asdict(item), "occurred_at": item.occurred_at.isoformat()})
                    for item in observations
                )
            ),
            "category_scores": category_scores,
            "category_pass_rates": pass_rates,
            "category_confidence_intervals": intervals,
            "sample_sizes": sample_sizes,
            "overall_score": overall_score,
            "overall_pass_rate": overall_pass_rate,
            "overall_confidence_interval": overall_interval,
            "process_score": round(mean(item.process_score for item in observations), 6),
            "latency_ms_mean": round(mean(item.latency_ms for item in observations), 3),
            "cost_usd_mean": round(mean(item.cost_usd for item in observations), 6),
            "eci": eci,
            "eci_calibrated": calibrated,
            "calibration_id": calibration_id,
            "limitations": tuple(limitations),
        }
        return AgentCapabilityReport(
            **body,
            report_sha256=_canonical_sha(body),
        )


def compare_agents(
    definitions: tuple[BenchmarkDefinition, ...],
    left: tuple[AgentObservation, ...],
    right: tuple[AgentObservation, ...],
    *,
    calibration: ECICalibration | None = None,
) -> dict[str, Any]:
    """Compare agents only on identical benchmark identities, baselines and resource budgets."""
    left_map = {item.benchmark_id: item for item in left}
    right_map = {item.benchmark_id: item for item in right}
    if set(left_map) != set(right_map):
        raise CapabilityEvaluationError("agents must be evaluated on identical benchmark IDs")
    if not left or not right or left[0].agent_id == right[0].agent_id:
        raise CapabilityEvaluationError("comparison requires two distinct agents")
    left_suites = {item.suite_version for item in left}
    right_suites = {item.suite_version for item in right}
    if left_suites != right_suites:
        raise CapabilityEvaluationError("agents used different benchmark suite versions")
    for benchmark_id in left_map:
        a, b = left_map[benchmark_id], right_map[benchmark_id]
        if (
            a.task_input_sha256 != b.task_input_sha256
            or a.baseline_id != b.baseline_id
            or a.evaluator_id != b.evaluator_id
            or a.evaluator_sha256 != b.evaluator_sha256
            or a.tool_policy_sha256 != b.tool_policy_sha256
            or a.latency_budget_ms != b.latency_budget_ms
            or not math.isclose(a.cost_budget_usd, b.cost_budget_usd, abs_tol=1e-12)
        ):
            raise CapabilityEvaluationError("paired agent comparison has mismatched inputs or budgets")
    evaluator = AgentCapabilityEvaluator()
    left_report = evaluator.evaluate(definitions, left, calibration=calibration)
    right_report = evaluator.evaluate(definitions, right, calibration=calibration)
    return {
        "schema": "whole-agent-comparison@1",
        "agents": (left_report, right_report),
        "same_benchmarks": True,
        "promotion_authorized": False,
        "winner": None,
        "limitations": (
            "comparison is descriptive; no winner is declared without preregistered sufficiency criteria",
            "Lab has no agent-promotion authority",
        ),
    }



def load_benchmark_suite(path: Path) -> tuple[BenchmarkDefinition, ...]:
    """Load and validate a pinned, public whole-agent task suite."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CapabilityEvaluationError("benchmark suite could not be read") from exc
    if not isinstance(raw, dict) or raw.get("schema") != "whole-agent-benchmark-suite@1":
        raise CapabilityEvaluationError("unsupported benchmark suite schema")
    version = raw.get("version")
    baseline_id = raw.get("baseline_id")
    tasks = raw.get("tasks")
    if not isinstance(version, str) or not version.strip():
        raise CapabilityEvaluationError("benchmark suite version is required")
    if not isinstance(baseline_id, str) or not baseline_id.strip():
        raise CapabilityEvaluationError("benchmark suite baseline is required")
    if not isinstance(tasks, list) or len(tasks) < len(CAPABILITIES):
        raise CapabilityEvaluationError("benchmark suite must cover all 20 capabilities")
    definitions: list[BenchmarkDefinition] = []
    for item in tasks:
        if not isinstance(item, dict):
            raise CapabilityEvaluationError("benchmark task must be an object")
        try:
            definition = BenchmarkDefinition(
                benchmark_id=item["benchmark_id"],
                category=item["category"],
                difficulty=item["difficulty"],
                prompt=item["prompt"],
                version=version,
                input_sha256=item["input_sha256"],
                correctness_criteria=item["correctness_criteria"],
                scoring_method=item["scoring_method"],
                controls=tuple(item["controls"]),
                negative_cases=tuple(item["negative_cases"]),
                baseline_id=baseline_id,
                expected_outcomes=tuple(item["expected_outcomes"]),
            )
        except (KeyError, TypeError) as exc:
            raise CapabilityEvaluationError("benchmark task schema is incomplete") from exc
        definition.validate()
        definitions.append(definition)
    if len({item.benchmark_id for item in definitions}) != len(definitions):
        raise CapabilityEvaluationError("benchmark IDs must be unique")
    if {item.category for item in definitions} != set(CAPABILITIES):
        raise CapabilityEvaluationError("benchmark suite must include every capability category")
    return tuple(definitions)
