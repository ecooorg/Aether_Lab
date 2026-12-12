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
