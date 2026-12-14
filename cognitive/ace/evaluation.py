"""Benchmark suite: ACE, its ablations and the baselines over several seeds, with raw metrics kept."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from benchmarks.baselines import handwritten, memorizer, random_search
from benchmarks.scoring import accuracy, brier_of, summarize
from benchmarks.task_families import BY_NAME

from ace import __version__
from ace.core.cycle import CycleConfig, run_cycle
from ace.memory.serialization import digest, pretty
from ace.program_learning.runner import Candidate
from ace.skill_library import SkillRegistry
from ace.world_model import WorldModel

SYSTEMS = ("ace", "ace_no_library", "ace_no_cegis", "ace_learning_disabled", "handwritten", "memorizer", "random_search")


def _ace_run(config_data: dict[str, Any], seed: int, *, use_library: bool, refine: bool, actions: int | None = None) -> dict[str, Any]:
    data = json.loads(json.dumps(config_data))
    data["use_library"] = use_library
    data["learn"]["refine"] = refine
    if actions is not None:
        data["limits"]["max_actions"] = actions
    config = CycleConfig.from_dict(data, seed)
    registry, world = SkillRegistry(), WorldModel()
    report = run_cycle(config, registry, world, data)
    library = registry.library()
    acc: dict[str, float] = {}
    false_accepted = 0
    for name in config.tasks:
        task = BY_NAME[name]
        skill = registry.get(name)
        if skill is None:
            acc[name] = accuracy(task, handwritten(task), seed)  # fallback: the fixed rule
            continue
        candidate = Candidate(skill.program, library)
        acc[name] = accuracy(task, candidate, seed)
        if acc[name] < 1.0:
            false_accepted += 1
    learned = len(report.new_skills)
    return {"accuracy": acc, "accepted": learned, "false_accepted": false_accepted, "learned": learned,
            "oracle_queries": report.totals["oracle_queries"], "candidates": report.totals["candidates"],
            "reused": sum(1 for s in report.new_skills if s.depends_on),
            "counterexamples": sum(a["counterexamples"] for a in report.actions),
            "brier": brier_of(world.transitions.records), "actions": len(report.actions),
            "programs": {s.skill_id: s.program for s in report.new_skills}}


def run_suite(config_data: dict[str, Any], seeds: list[int], samples: int = 20_000) -> dict[str, Any]:
    started = time.monotonic()
    per_system: dict[str, list[dict[str, Any]]] = {name: [] for name in SYSTEMS}
    names = config_data["tasks"]
    for seed in seeds:
        per_system["ace"].append(_ace_run(config_data, seed, use_library=True, refine=True))
        per_system["ace_no_library"].append(_ace_run(config_data, seed, use_library=False, refine=True))
        per_system["ace_no_cegis"].append(_ace_run(config_data, seed, use_library=True, refine=False))
        per_system["ace_learning_disabled"].append(_ace_run(config_data, seed, use_library=True, refine=True, actions=0))
        per_system["handwritten"].append({"accuracy": {n: accuracy(BY_NAME[n], handwritten(BY_NAME[n]), seed) for n in names}})
        per_system["memorizer"].append({"accuracy": {n: accuracy(BY_NAME[n], memorizer(BY_NAME[n], seed), seed) for n in names}})
        per_system["random_search"].append({"accuracy": {n: accuracy(BY_NAME[n], random_search(BY_NAME[n], seed, samples), seed) for n in names}})
    summary = {name: summarize(runs) for name, runs in per_system.items()}
    return {"schema": "ace-evaluation@1", "learner_version": __version__, "config_digest": digest(config_data), "seeds": seeds,
            "random_search_samples": samples, "summary": summary, "raw": per_system,
            "elapsed_seconds": round(time.monotonic() - started, 1)}


def render_markdown(result: dict[str, Any]) -> str:
    lines = ["# ACE evaluation", "", f"Learner {result['learner_version']}, seeds {result['seeds']}, config `{result['config_digest'][:12]}`.", "",
             "| system | task success | mean accuracy | examples/skill | reuse | false acceptance | candidates/run |", "|---|---|---|---|---|---|---|"]
    fmt = lambda v: "n/a" if v is None else f"{v:.3f}"  # noqa: E731
    for name in SYSTEMS:
        s = result["summary"][name]
        lines.append(f"| {name} | {fmt(s['task_success_rate'])} | {fmt(s['mean_accuracy'])} | {fmt(s['examples_per_skill'])} | "
                     f"{fmt(s['skill_reuse_rate'])} | {fmt(s['false_acceptance_rate'])} | {fmt(s['candidates_per_run'])} |")
    lines += ["", "Raw per-seed values are in `evaluation.json`. Success means exact agreement with the checker on an unseen evaluation split.", ""]
    return "\n".join(lines)


def write_report(result: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "evaluation.json").write_text(pretty(result), encoding="utf-8")
    (out / "evaluation.md").write_text(render_markdown(result), encoding="utf-8")


PLANNERS = ("utility", "efe", "cheapest_first", "largest_first")


def run_planner_comparison(config_data: dict[str, Any], seeds: list[int]) -> dict[str, Any]:
    """ACE-3: the utility planner against fixed-rule planners, same tasks, constraints, learner and seeds.

    Per run: actions until every task is verified (None if the action limit stopped the run first), candidates and oracle
    queries spent, tasks learned. Raw per-seed values are kept; differences are reported, not tested for significance.
    """
    names = list(config_data["tasks"])
    raw: dict[str, list[dict[str, Any]]] = {name: [] for name in PLANNERS}
    for planner in PLANNERS:
        for seed in seeds:
            data = json.loads(json.dumps(config_data))
            data["planner"] = planner
            config = CycleConfig.from_dict(data, seed)
            registry, world = SkillRegistry(), WorldModel()
            report = run_cycle(config, registry, world, data)
            done = len(registry.verified()) == len(names)
            raw[planner].append({"seed": seed, "learned": len(report.new_skills), "all_learned": done,
                                 "actions_to_all_learned": len(report.actions) if done else None, "actions": len(report.actions),
                                 "candidates": report.totals["candidates"], "oracle_queries": report.totals["oracle_queries"],
                                 "stop_reason": report.stop_reason, "brier": brier_of(world.transitions.records)})

    def mean(values: list[float]) -> float | None:
        return round(sum(values) / len(values), 3) if values else None

    summary = {}
    for planner, runs in raw.items():
        finished = [r["actions_to_all_learned"] for r in runs if r["actions_to_all_learned"] is not None]
        summary[planner] = {"runs": len(runs), "all_learned_rate": round(len(finished) / len(runs), 3),
                            "mean_actions_to_all_learned": mean(finished), "mean_candidates": mean([r["candidates"] for r in runs]),
                            "mean_oracle_queries": mean([r["oracle_queries"] for r in runs]),
                            "mean_learned": mean([r["learned"] for r in runs])}
    return {"schema": "ace-planner-comparison@1", "learner_version": __version__, "config_digest": digest(config_data),
            "seeds": seeds, "summary": summary, "raw": raw}


def render_planner_markdown(result: dict[str, Any]) -> str:
    lines = ["# ACE planner comparison", "", f"Learner {result['learner_version']}, seeds {result['seeds']}, config `{result['config_digest'][:12]}`.", "",
             "| planner | all learned | actions to all learned | candidates/run | oracle queries/run | learned/run |", "|---|---|---|---|---|---|"]
    fmt = lambda v: "n/a" if v is None else f"{v:.3f}"  # noqa: E731
    for name in PLANNERS:
        s = result["summary"][name]
        lines.append(f"| {name} | {fmt(s['all_learned_rate'])} | {fmt(s['mean_actions_to_all_learned'])} | {fmt(s['mean_candidates'])} | "
                     f"{fmt(s['mean_oracle_queries'])} | {fmt(s['mean_learned'])} |")
    lines += ["", "Same learner, constraints and seeds; only the choice of the next action differs. Raw values are in `planner_comparison.json`.", ""]
    return "\n".join(lines)


def write_planner_report(result: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "planner_comparison.json").write_text(pretty(result), encoding="utf-8")
    (out / "planner_comparison.md").write_text(render_planner_markdown(result), encoding="utf-8")


def _heldout_run(config_data: dict[str, Any], seed: int, registry: SkillRegistry, world: WorldModel) -> dict[str, Any]:
    config = CycleConfig.from_dict(config_data, seed)
    before = set(registry.ids())
    report = run_cycle(config, registry, world, config_data)
    library = registry.library()
    learned = [s.skill_id for s in report.new_skills if s.skill_id in config.tasks]
    wrong = 0
    for name in learned:
        skill = registry.get(name)
        if skill is not None and accuracy(BY_NAME[name], Candidate(skill.program, library), seed) < 1.0:
            wrong += 1
    return {"seed": seed, "learned": len(learned), "learned_tasks": sorted(learned), "false_accepted": wrong, "actions": len(report.actions),
            "candidates": report.totals["candidates"], "oracle_queries": report.totals["oracle_queries"],
            "reused": sum(1 for s in report.new_skills if s.depends_on),
            "dependencies": {s.skill_id: sorted(s.depends_on) for s in report.new_skills if s.depends_on},
            "stop_reason": report.stop_reason,
            "carried_in": len(before)}


def run_transfer(experience_config: dict[str, Any], heldout_config: dict[str, Any], seeds: list[int]) -> dict[str, Any]:
    """ACE-4: does experience from the demonstrator help on a held-out family? Same seeds, learner and limits.

    ``fresh`` starts from an empty library and world model; ``experienced`` first runs the demonstrator cycle (a disjoint task set,
    checked here) and carries its skills and transition statistics over. Nothing about the held-out tasks is used in the first phase.
    """
    overlap = set(experience_config["tasks"]) & set(heldout_config["tasks"])
    if overlap:
        raise ValueError(f"experience and held-out tasks overlap: {sorted(overlap)}")
    raw: dict[str, list[dict[str, Any]]] = {"fresh": [], "experienced": []}
    for seed in seeds:
        raw["fresh"].append(_heldout_run(heldout_config, seed, SkillRegistry(), WorldModel()))
        registry, world = SkillRegistry(), WorldModel()
        run_cycle(CycleConfig.from_dict(experience_config, seed), registry, world, experience_config)
        raw["experienced"].append(_heldout_run(heldout_config, seed, registry, world))

    def mean(key: str, runs: list[dict[str, Any]]) -> float:
        return round(sum(r[key] for r in runs) / len(runs), 3)

    summary = {name: {"mean_learned": mean("learned", runs), "mean_actions": mean("actions", runs), "mean_candidates": mean("candidates", runs),
                      "mean_oracle_queries": mean("oracle_queries", runs), "mean_reused": mean("reused", runs),
                      "false_accepted_total": sum(r["false_accepted"] for r in runs)} for name, runs in raw.items()}
    return {"schema": "ace-transfer@1", "learner_version": __version__, "experience_digest": digest(experience_config),
            "heldout_digest": digest(heldout_config), "heldout_tasks": heldout_config["tasks"], "seeds": seeds, "summary": summary, "raw": raw}


def render_transfer_markdown(result: dict[str, Any]) -> str:
    lines = ["# ACE transfer to a held-out family", "", f"Learner {result['learner_version']}, seeds {result['seeds']}, held-out tasks: "
             + ", ".join(f"`{n}`" for n in result["heldout_tasks"]) + ".", "",
             "| start | learned of 6 | actions | candidates | oracle queries | reuse | false acceptance |", "|---|---|---|---|---|---|---|"]
    for name in ("fresh", "experienced"):
        s = result["summary"][name]
        lines.append(f"| {name} | {s['mean_learned']:.3f} | {s['mean_actions']:.3f} | {s['mean_candidates']:.1f} | {s['mean_oracle_queries']:.1f} | "
                     f"{s['mean_reused']:.3f} | {s['false_accepted_total']} |")
    lines += ["", "`experienced` carries the skills and transition statistics of the demonstrator run with the same seed; the held-out tasks are "
              "disjoint from it. Raw per-seed values are in `transfer.json`.", ""]
    return "\n".join(lines)


def write_transfer_report(result: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "transfer.json").write_text(pretty(result), encoding="utf-8")
    (out / "transfer.md").write_text(render_transfer_markdown(result), encoding="utf-8")


CALIBRATION_GRID: dict[str, list[float]] = {"information": [0.0, 1.0], "growth": [0.0, 1.0], "cost": [1.0, 2.0, 4.0], "risk": [1.0, 3.0]}


def _planner_score(config_data: dict[str, Any], seeds: list[int]) -> dict[str, float]:
    """Mean actions (all runs, the action limit counts as the limit) and candidates over seeds for one configuration."""
    actions, candidates, finished = [], [], 0
    for seed in seeds:
        registry, world = SkillRegistry(), WorldModel()
        report = run_cycle(CycleConfig.from_dict(config_data, seed), registry, world, config_data)
        actions.append(len(report.actions))
        candidates.append(report.totals["candidates"])
        finished += len(registry.verified()) == len(config_data["tasks"])
    return {"mean_actions": round(sum(actions) / len(actions), 3), "mean_candidates": round(sum(candidates) / len(candidates), 1),
            "all_learned_rate": round(finished / len(seeds), 3)}


def run_calibration(config_data: dict[str, Any], train_seeds: list[int], eval_seeds: list[int]) -> dict[str, Any]:
    """ACE-3: pick utility weights on TRAIN seeds only (grid, lowest mean actions then candidates), then compare on disjoint EVAL seeds."""
    import itertools

    if set(train_seeds) & set(eval_seeds):
        raise ValueError("train and evaluation seeds overlap")
    names = list(CALIBRATION_GRID)
    grid = []
    for values in itertools.product(*(CALIBRATION_GRID[n] for n in names)):
        data = json.loads(json.dumps(config_data))
        data["planner"] = "utility"
        data["weights"] = dict(zip(names, values, strict=True))
        grid.append({"weights": data["weights"], **_planner_score(data, train_seeds)})
    best = min(grid, key=lambda g: (g["mean_actions"], g["mean_candidates"]))
    evaluation: dict[str, Any] = {}
    for label, planner, weights in (("utility_default", "utility", {}), ("utility_calibrated", "utility", best["weights"]),
                                    ("largest_first", "largest_first", {}), ("cheapest_first", "cheapest_first", {})):
        data = json.loads(json.dumps(config_data))
        data["planner"], data["weights"] = planner, weights
        evaluation[label] = _planner_score(data, eval_seeds)
    return {"schema": "ace-calibration@1", "learner_version": __version__, "config_digest": digest(config_data), "train_seeds": train_seeds,
            "eval_seeds": eval_seeds, "grid": grid, "chosen": best, "evaluation": evaluation}


def render_calibration_markdown(result: dict[str, Any]) -> str:
    lines = ["# ACE utility-weight calibration", "", f"Learner {result['learner_version']}, config `{result['config_digest'][:12]}`; weights chosen on seeds "
             f"{result['train_seeds']} only ({len(result['grid'])} grid points); evaluated on disjoint seeds {result['eval_seeds']}.", "",
             f"Chosen weights: `{result['chosen']['weights']}` (train mean actions {result['chosen']['mean_actions']}).", "",
             "| planner | mean actions | mean candidates | all learned |", "|---|---|---|---|"]
    for name, s in result["evaluation"].items():
        lines.append(f"| {name} | {s['mean_actions']} | {s['mean_candidates']} | {s['all_learned_rate']} |")
    lines += ["", "Raw grid values are in `calibration.json`.", ""]
    return "\n".join(lines)


def write_calibration_report(result: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "calibration.json").write_text(pretty(result), encoding="utf-8")
    (out / "calibration.md").write_text(render_calibration_markdown(result), encoding="utf-8")
