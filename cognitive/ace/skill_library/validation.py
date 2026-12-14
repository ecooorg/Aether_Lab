"""Structural validation, precondition checks and independent re-verification of skills."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from benchmarks.task_families import BY_NAME

from ace.program_learning.dsl import LIST, DslError, Program, infer, signatures
from ace.verification.acceptance import AcceptancePolicy, AcceptanceDecision, decide

from .schema import SKILL_ID, STATUSES, Skill

REQUIRED_EVIDENCE = ("learner_version", "seed", "config_digest", "learn_status")


def validate_skill(skill: Skill, known: Mapping[str, Any] | None = None) -> list[str]:
    """Return a list of problems (empty means structurally valid). ``known`` is the library the skill may call."""
    errors: list[str] = []
    if not SKILL_ID.match(skill.skill_id):
        errors.append("bad skill id")
    if skill.status not in STATUSES:
        errors.append("bad status")
    if skill.version < 1:
        errors.append("version must be positive")
    if skill.input_types != [LIST]:
        errors.append("only list -> value skills are supported")
    if skill.output_type not in ("int", "list"):
        errors.append("bad output type")
    try:
        program = Program.parse(skill.program)
        result = infer(program.body, dict(program.params), signatures(known))
        if result != skill.output_type:
            errors.append(f"program returns {result}, not {skill.output_type}")
    except (DslError, KeyError, ValueError) as error:
        errors.append(f"program invalid: {error}")
    for key in REQUIRED_EVIDENCE:
        if key not in skill.evidence:
            errors.append(f"evidence missing {key}")
    if skill.status == "verified":
        if skill.holdout.get("accuracy") is None or skill.holdout.get("size", 0) <= 0:
            errors.append("verified skill needs holdout evidence")
        if not skill.training_examples:
            errors.append("verified skill needs training examples")
    for dependency in skill.depends_on:
        if known is None or dependency not in known:
            errors.append(f"dependency {dependency} is not a verified skill")
    return errors


def check_preconditions(skill: Skill, x: list[int]) -> tuple[bool, list[str]]:
    """Whether an input lies inside the domain the skill was verified on. Outside it the skill must not be applied blindly."""
    reasons: list[str] = []
    limit = skill.preconditions.get("max_length")
    low, high = skill.preconditions.get("value_range", [None, None])
    if limit is not None and len(x) > limit:
        reasons.append(f"length {len(x)} exceeds verified maximum {limit}")
    if low is not None and any(v < low or v > high for v in x):
        reasons.append(f"values outside verified range [{low}, {high}]")
    return (not reasons, reasons)


def reverify(skill: Skill, policy: AcceptancePolicy, known: Mapping[str, Any] | None = None) -> AcceptanceDecision:
    """Do not trust the stored evidence: re-run the acceptance policy on the skill's own program."""
    task = BY_NAME.get(skill.task_name)
    if task is None:
        return AcceptanceDecision(False, ["unknown task"])
    seed = skill.evidence.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool):
        return AcceptanceDecision(False, ["evidence seed missing"])
    return decide(skill.program, task, policy, seed=seed, skills=known)
