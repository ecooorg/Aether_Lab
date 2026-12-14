"""The integrated cognitive cycle: observe, represent, assess, goals, prioritize, predict, experiment, compare,
learn, verify, consolidate, reflect. One run performs a bounded number of actions, then stops cleanly."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

from benchmarks.datasets import MAX_LEN, VALUE_RANGE
from benchmarks.task_families import BY_NAME

from ace import __version__
from ace.memory.serialization import digest
from ace.planner.bounded_search import plan
from ace.planner.utility import SCORES, UtilityWeights
from ace.planner.candidates import generate
from ace.planner.heuristic import POLICIES, heuristic_plan
from ace.program_learning.cegis import LearnConfig, learn
from ace.skill_library import Skill, SkillRegistry
from ace.verification.acceptance import AcceptancePolicy, decide
from ace.world_model import Fact, WorldModel, default_constraints

from .goals import generate_goals
from .limits import Budget, LimitReached, Limits

STEPS = ("observe", "represent", "assess", "generate_goals", "prioritize", "predict", "experiment", "compare",
         "learn", "verify", "consolidate", "reflect")


@dataclass
class CycleConfig:
    name: str
    tasks: list[str]
    limits: Limits
    budgets: dict[str, int]
    learn: LearnConfig
    policy: AcceptancePolicy
    use_library: bool = True
    plan_depth: int = 3
    plan_width: int = 4
    planner: str = "utility"  # "utility", "efe" or a heuristic baseline from ace.planner.heuristic.POLICIES
    weights: dict[str, float] = field(default_factory=dict)  # optional utility weights; empty = the uncalibrated defaults

    @staticmethod
    def from_dict(data: dict[str, Any], seed: int) -> "CycleConfig":
        learn_cfg = {**data["learn"], "seed": seed}
        return CycleConfig(data["name"], list(data["tasks"]), Limits(**data["limits"]), dict(data["budgets"]),
                           LearnConfig(**learn_cfg), AcceptancePolicy(**data["policy"]),
                           use_library=data.get("use_library", True), planner=str(data.get("planner", "utility")),
                           weights={k: float(v) for k, v in data.get("weights", {}).items()})


@dataclass
class CycleReport:
    actions: list[dict[str, Any]] = field(default_factory=list)
    new_skills: list[Skill] = field(default_factory=list)
    stop_reason: str = "completed"
    totals: dict[str, int] = field(default_factory=dict)
    steps_seen: list[str] = field(default_factory=list)

    def result_digest(self) -> str:
        """Digest of everything deterministic about the result (no wall-clock values)."""
        skills = []
        for skill in self.new_skills:
            data = skill.to_dict()
            data["evidence"] = {k: v for k, v in data["evidence"].items() if k != "code_sha"}  # the commit may differ between runs
            skills.append(digest(data))
        return digest({"actions": self.actions, "skills": skills, "stop": self.stop_reason})


def _skill_ids(program: str) -> list[str]:
    return sorted({token[1:].split(")")[0] for token in program.replace("(", " ( ").split() if token.startswith("@")})


def _build_skill(task_name: str, program: str, result: Any, decision: Any, config: CycleConfig, config_digest: str,
                 version: int) -> Skill:
    task = BY_NAME[task_name]
    return Skill(
        skill_id=task.name, version=version, program=program, input_types=["list"], output_type=task.out_type,
        task_family=task.family, task_name=task.name,
        preconditions={"input_type": "list", "max_length": MAX_LEN, "value_range": list(VALUE_RANGE)},
        postconditions=list(task.postconditions),
        limitations=[f"Verified only on lists of at most {MAX_LEN} integers in [{VALUE_RANGE[0]}, {VALUE_RANGE[1]}].",
                     "Verified by holdout and counterexample search, not by proof."],
        training_examples=[{"input": list(x), "output": y} for x, y in result.examples[:30]],
        holdout={"size": decision.metrics["holdout_size"], "accuracy": decision.metrics["holdout_accuracy"], "seed": config.learn.seed},
        counterexamples=[{"input": list(c.input), "expected": c.expected if isinstance(c.expected, int) else list(c.expected),
                          "reason": c.reason} for c in result.counterexamples[:20]],
        status="verified",
        evidence={"learner_version": __version__, "seed": config.learn.seed, "config_digest": config_digest,
                  "learn_status": result.status, "iterations": result.iterations, "oracle_queries": result.oracle_queries,
                  "candidates": result.candidates, "code_sha": os.environ.get("GITHUB_SHA", "unknown")[:40]},
        cost={"max_steps": decision.metrics["max_steps"]}, depends_on=_skill_ids(program))


def run_cycle(config: CycleConfig, registry: SkillRegistry, world: WorldModel, config_data: dict[str, Any]) -> CycleReport:
    config_digest = digest(config_data)
    report = CycleReport(totals={"candidates": 0, "oracle_queries": 0})
    budget = Budget(config.limits)
    constraints = default_constraints(max(config.budgets.values()))
    seen = report.steps_seen
    try:
        while True:
            budget.check_time()
            # 1 observe, 2 represent
            seen.append("observe")
            verified = set(registry.verified())
            seen.append("represent")
            world.state.put(Fact("library:verified_count", "observed", len(verified), 1.0, [f"registry:{len(registry.ids())}"]))
            # 3 assess, 4 generate goals
            seen.append("assess")
            seen.append("generate_goals")
            goals = generate_goals(registry, config.tasks)
            if not goals:
                report.stop_reason = "no_open_goals"
                break
            # 5 prioritize
            seen.append("prioritize")
            candidates = generate(goals, config.budgets)
            if config.planner in SCORES:
                chosen = plan(candidates, goals, world, verified, constraints, depth=config.plan_depth,
                              width=config.plan_width, max_budget=max(config.budgets.values()),
                              weights=UtilityWeights(**config.weights), score=SCORES[config.planner])
            elif config.planner in POLICIES:
                exhausted = {k[len("exhausted:"):]: int(f.value) for k, f in world.state.facts.items() if k.startswith("exhausted:")}
                chosen = heuristic_plan(config.planner, candidates, goals, verified, constraints,
                                        max_budget=max(config.budgets.values()), exhausted=exhausted)
            else:
                raise ValueError(f"unknown planner {config.planner!r}")
            if chosen is None:
                report.stop_reason = "no_permitted_action"
                break
            action = chosen.actions[0]
            task = BY_NAME[action.task]
            budget.spend_action()
            # 6 predict
            seen.append("predict")
            prediction = world.transitions.predict(task.name, task.family, action.key)
            world.state.put(Fact(f"prediction:{task.name}", "prediction", round(prediction.p_success, 4), prediction.p_success))
            # 7 experiment
            seen.append("experiment")
            skills = registry.library() if config.use_library else None
            budget.check_totals()
            # the action may spend at most its own budget AND what is left of the cycle-wide budget
            local = Budget(Limits(**{**config.limits.__dict__, "max_candidates": min(action.budget_candidates, budget.remaining_candidates()),
                                     "max_oracle_queries": budget.remaining_queries()}))
            result = learn(task, local, config.learn, skills)
            budget.charge(result.candidates, result.oracle_queries)
            report.totals["candidates"] += result.candidates
            report.totals["oracle_queries"] += result.oracle_queries
            # 10 verify (acceptance runs before the outcome is compared, so success means "verified skill")
            seen.append("verify")
            decision = decide(result.program, task, config.policy, seed=config.learn.seed, skills=skills) if result.program else None
            success = bool(decision and decision.accepted)
            # 8 compare, 9 learn
            seen.append("compare")
            error = abs(prediction.p_success - (1.0 if success else 0.0))
            seen.append("learn")
            world.transitions.observe(task.name, task.family, action.key, success, prediction.p_success)
            for counter in result.counterexamples:
                world.state.put(Fact(f"counterexample:{task.name}:{'_'.join(map(str, counter.input)) or 'empty'}", "counterexample",
                                     list(counter.input), 1.0, [f"cegis:{task.name}"]))
            if result.status == "budget":
                previous = world.state.facts.get(f"exhausted:{task.name}")
                world.state.facts.pop(f"exhausted:{task.name}", None)
                world.state.put(Fact(f"exhausted:{task.name}", "observed", max(action.budget_candidates, int(previous.value) if previous else 0),
                                     1.0, [f"cegis:{task.name}"]))
            if result.program and not success:
                world.state.put(Fact(f"hypothesis:{task.name}", "hypothesis", result.program, 0.2))
            # 11 consolidate
            seen.append("consolidate")
            if success and decision is not None:
                current = registry.get(task.name)
                skill = _build_skill(task.name, result.program or "", result, decision, config, config_digest,
                                     (current.version + 1) if current else 1)
                registry.register(skill, decision)
                report.new_skills.append(skill)
                world.state.put(Fact(f"skill:{task.name}", "observed", skill.program, 1.0, [f"acceptance:{task.name}"]))
            # 12 reflect
            seen.append("reflect")
            report.actions.append({
                "task": task.name, "tier": action.tier, "family": task.family, "planner": config.planner, "predicted": round(prediction.p_success, 4), "success": success,
                "prediction_error": round(error, 4), "learn_status": result.status, "program": result.program,
                "iterations": result.iterations, "candidates": result.candidates, "oracle_queries": result.oracle_queries,
                "counterexamples": len(result.counterexamples),
                "acceptance": None if decision is None else {"accepted": decision.accepted, "reasons": decision.reasons,
                                                              "metrics": decision.metrics},
                "plan": chosen.explanation["sequence"], "rejected": sorted(chosen.explanation["rejected"]),
                "considered": chosen.explanation.get("considered", {})})
    except LimitReached as stop:
        report.stop_reason = str(stop)
    return report
