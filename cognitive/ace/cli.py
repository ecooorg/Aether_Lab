"""Command line: run-experiment, evaluate, finalize, compact, reproduce, validate-state.

Exit codes: 0 success, 2 refused or invalid (nothing was changed), 3 finalize only: the experiment was superseded by another one
(nothing was changed, not an error), 1 unexpected error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from ace import __version__
from ace.core.cycle import CycleConfig, run_cycle
from ace.evaluation import run_calibration, run_planner_comparison, run_suite, run_transfer, write_calibration_report, write_planner_report, write_report, write_transfer_report
from ace.memory.ledger import Ledger, LedgerError, StaleExperiment, apply_delta
from ace.memory.serialization import SchemaError, digest, pretty, read_json, require_valid, validate
from ace.memory.snapshots import compact
from ace.world_model import WorldModel


def _load_config(path: Path) -> dict[str, Any]:
    data = read_json(path)
    require_valid("experiment_config", data)
    return data


def build_delta(config_data: dict[str, Any], seed: int, run_id: str, ledger: Ledger, out: Path) -> dict[str, Any]:
    """Run one bounded experiment from the ledger's current state and write its delta (never the ledger itself)."""
    registry = ledger.load_registry()
    previous = ledger.load_world_model()
    world = WorldModel.from_dict(previous) if previous else WorldModel()
    head = ledger.head()
    if config_data.get("curriculum"):  # self-generated curriculum: the family follows the ledger head, so every run is new
        from benchmarks.task_families.generated import MAX_SEED, family

        config_data = {**config_data, "tasks": [task.name for task in family(min(int(head["seq"]) + 1, MAX_SEED))]}
    config = CycleConfig.from_dict(config_data, seed)
    report = run_cycle(config, registry, world, config_data)
    out.mkdir(parents=True, exist_ok=True)
    (out / "skills").mkdir(exist_ok=True)
    for skill in report.new_skills:
        (out / "skills" / f"{skill.skill_id}.json").write_text(pretty(skill.to_dict()), encoding="utf-8")
    (out / "world_model.json").write_text(pretty(world.to_dict()), encoding="utf-8")
    record = {
        "schema": "ace-experiment-record@1", "run_id": run_id, "config_digest": digest(config_data), "seed": seed,
        "code_sha": os.environ.get("GITHUB_SHA", "local")[:40], "learner_version": __version__, "policy": config_data["policy"],
        "result_digest": report.result_digest(), "input_head": head,
        "skills": [{"skill_id": s.skill_id, "digest": s.digest()} for s in report.new_skills],
        "actions": [{k: a[k] for k in ("task", "tier", "family", "planner", "success", "predicted", "learn_status", "program", "candidates", "oracle_queries")}
                    for a in report.actions],
        "calibration": world.transitions.calibration()}
    require_valid("experiment_record", record)
    (out / "record.json").write_text(pretty(record), encoding="utf-8")
    (out / "report.json").write_text(pretty({"stop_reason": report.stop_reason, "totals": report.totals, "actions": report.actions,
                                             "steps_seen": sorted(set(report.steps_seen))}), encoding="utf-8")
    return record


def cmd_run(args: argparse.Namespace) -> int:
    config_data = _load_config(Path(args.config))
    ledger = Ledger(Path(args.ledger_dir))
    problems = ledger.verify_chain()
    if problems:
        print("ledger invalid: " + problems[0], file=sys.stderr)
        return 2
    record = build_delta(config_data, args.seed, args.run_id, ledger, Path(args.out_dir))
    print(json.dumps({"run_id": record["run_id"], "skills": [s["skill_id"] for s in record["skills"]], "result_digest": record["result_digest"]}))
    return 0


def cmd_finalize(args: argparse.Namespace) -> int:
    try:
        entry = apply_delta(Ledger(Path(args.ledger_dir)), Path(args.delta), args.run_id)
    except StaleExperiment as error:  # two experiments started from the same state: the second is dropped, which is not a failure
        print(f"SUPERSEDED: {error}", file=sys.stderr)
        return 3
    except (LedgerError, SchemaError, ValueError, OSError) as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"seq": entry["seq"], "hash": entry["hash"]}))
    return 0


def cmd_evaluate(args: argparse.Namespace) -> int:
    config_data = _load_config(Path(args.config))
    seeds = [int(item) for item in args.seeds.split(",")]
    write_report(run_suite(config_data, seeds, samples=args.samples), Path(args.out))
    return 0


def cmd_compare_planners(args: argparse.Namespace) -> int:
    config_data = _load_config(Path(args.config))
    seeds = [int(item) for item in args.seeds.split(",")]
    write_planner_report(run_planner_comparison(config_data, seeds), Path(args.out))
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    config_data = _load_config(Path(args.config))
    train = [int(item) for item in args.train_seeds.split(",")]
    evaluation = [int(item) for item in args.eval_seeds.split(",")]
    write_calibration_report(run_calibration(config_data, train, evaluation), Path(args.out))
    return 0


def cmd_transfer(args: argparse.Namespace) -> int:
    experience = _load_config(Path(args.experience_config))
    heldout = _load_config(Path(args.heldout_config))
    seeds = [int(item) for item in args.seeds.split(",")]
    write_transfer_report(run_transfer(experience, heldout, seeds), Path(args.out))
    return 0


def cmd_compact(args: argparse.Namespace) -> int:
    try:
        target = compact(Path(args.ledger_dir), keep_recent=args.keep_recent)
    except ValueError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 2
    print(str(target) if target else "nothing to compact")
    return 0


def cmd_reproduce(args: argparse.Namespace) -> int:
    """Re-run a recorded experiment from its inputs and compare the deterministic result digest."""
    record = read_json(Path(args.record))
    require_valid("experiment_record", record)
    config_data = _load_config(Path(args.config))
    if digest(config_data) != record["config_digest"]:
        print("REFUSED: configuration differs from the recorded one", file=sys.stderr)
        return 2
    ledger = Ledger(Path(args.ledger_dir))
    if ledger.head() != record["input_head"]:
        print("REFUSED: the ledger is not at the recorded input state", file=sys.stderr)
        return 2
    again = build_delta(config_data, record["seed"], record["run_id"], ledger, Path(args.out_dir))
    same = again["result_digest"] == record["result_digest"]
    print(json.dumps({"reproduced": same, "recorded": record["result_digest"], "rerun": again["result_digest"]}))
    return 0 if same else 2


def cmd_validate(args: argparse.Namespace) -> int:
    root = Path(args.dir)
    problems: list[str] = []
    for path in sorted((root / "skills").glob("*.json")) if (root / "skills").is_dir() else []:
        problems += [f"{path.name}: {p}" for p in validate("skill", read_json(path))]
    world = root / "world_model.json"
    if world.is_file():
        problems += [f"world_model.json: {p}" for p in validate("world_model", read_json(world))]
    ledger = Ledger(root)
    problems += ledger.verify_chain() + ledger.verify_state()
    for problem in problems:
        print(problem, file=sys.stderr)
    print("state valid" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ace")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run-experiment")
    run.add_argument("--config", required=True)
    run.add_argument("--ledger-dir", required=True)
    run.add_argument("--out-dir", required=True)
    run.add_argument("--seed", type=int, default=0)
    run.add_argument("--run-id", required=True)
    run.set_defaults(func=cmd_run)
    fin = sub.add_parser("finalize")
    fin.add_argument("--delta", required=True)
    fin.add_argument("--ledger-dir", required=True)
    fin.add_argument("--run-id", required=True)
    fin.set_defaults(func=cmd_finalize)
    ev = sub.add_parser("evaluate")
    ev.add_argument("--config", required=True)
    ev.add_argument("--seeds", default="0,1,2,3,4")
    ev.add_argument("--samples", type=int, default=20000)
    ev.add_argument("--out", required=True)
    ev.set_defaults(func=cmd_evaluate)
    cmp_ = sub.add_parser("compare-planners")
    cmp_.add_argument("--config", required=True)
    cmp_.add_argument("--seeds", default="0,1,2,3,4,5,6,7")
    cmp_.add_argument("--out", required=True)
    cmp_.set_defaults(func=cmd_compare_planners)
    cal = sub.add_parser("calibrate")
    cal.add_argument("--config", required=True)
    cal.add_argument("--train-seeds", default="100,101,102,103,104,105")
    cal.add_argument("--eval-seeds", default="0,1,2,3,4,5,6,7")
    cal.add_argument("--out", required=True)
    cal.set_defaults(func=cmd_calibrate)
    tr = sub.add_parser("transfer")
    tr.add_argument("--experience-config", required=True)
    tr.add_argument("--heldout-config", required=True)
    tr.add_argument("--seeds", default="0,1,2,3,4,5,6,7")
    tr.add_argument("--out", required=True)
    tr.set_defaults(func=cmd_transfer)
    comp = sub.add_parser("compact")
    comp.add_argument("--ledger-dir", required=True)
    comp.add_argument("--keep-recent", type=int, default=5)
    comp.set_defaults(func=cmd_compact)
    rep = sub.add_parser("reproduce")
    rep.add_argument("--record", required=True)
    rep.add_argument("--config", required=True)
    rep.add_argument("--ledger-dir", required=True)
    rep.add_argument("--out-dir", required=True)
    rep.set_defaults(func=cmd_reproduce)
    val = sub.add_parser("validate-state")
    val.add_argument("--dir", required=True)
    val.set_defaults(func=cmd_validate)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
