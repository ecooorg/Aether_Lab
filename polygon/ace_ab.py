"""ACE library A/B on a fixed held-out set (lab plan phase L5).

Question from the 48-hour trial: does bounding the searched skill library (ACE 0.33.7) restore learning that fell while
the library grew to thousands of skills? Same held-out config (``heldout_v1``, six tasks fixed before any result), same
seeds, same limits, same library snapshot (Cognitive_Lab ``ace-ledger``); skills whose id is a held-out task are
removed so no arm starts with the answer. Arms:

- ``none``: no library (control);
- ``raw``: every library skill is searched, as before 0.33.7;
- ``dedupe``: behavioural dedupe, no cap;
- ``cap200``: behavioural dedupe and the 200 smallest skills (current default).
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from pathlib import Path
from typing import Any

COGNITIVE = Path(__file__).resolve().parents[1] / "cognitive"
ARMS = ("none", "raw", "dedupe", "cap200")
HELDOUT = COGNITIVE / "experiments" / "configs" / "heldout_v1.json"


def _modules() -> Any:
    if str(COGNITIVE) not in sys.path:
        sys.path.insert(0, str(COGNITIVE))
    import ace
    from ace import evaluation
    from ace.program_learning import synthesizer
    from ace.skill_library.registry import SkillRegistry
    from ace.world_model import WorldModel

    return ace, evaluation, synthesizer, SkillRegistry, WorldModel


def load_library(ledger_dir: Path, exclude: set[str]) -> Any:
    _, _, _, SkillRegistry, _ = _modules()
    registry = SkillRegistry.load(ledger_dir)
    removed = set(exclude)
    changed = True
    while changed:  # a skill that calls a removed skill cannot run either
        changed = False
        for skill_id, skill in list(registry.skills.items()):
            calls = set(skill.depends_on) | {
                t[1:] for t in skill.program.replace("(", " ").replace(")", " ").split() if t.startswith("@")
            }
            if skill_id in removed or calls & removed:
                del registry.skills[skill_id]
                removed.add(skill_id)
                changed = True
    return registry


def run_arm(arm: str, seed: int, ledger_dir: Path) -> dict[str, Any]:
    ace, evaluation, synthesizer, SkillRegistry, WorldModel = _modules()
    config = json.loads(HELDOUT.read_text(encoding="utf-8"))
    tasks = set(config["tasks"])
    registry = SkillRegistry() if arm == "none" else load_library(ledger_dir, tasks)
    config["use_library"] = arm != "none"
    original_select, original_cap = synthesizer.select_library, synthesizer.MAX_LIBRARY_OPS
    try:
        if arm == "raw":
            synthesizer.select_library = lambda skills, candidates, cap=None: sorted(candidates)
        elif arm == "dedupe":
            synthesizer.MAX_LIBRARY_OPS = 10**9
        elif arm == "cap200":
            synthesizer.MAX_LIBRARY_OPS = 200
        started = time.monotonic()
        result = evaluation._heldout_run(config, seed, copy.deepcopy(registry), WorldModel())
        result["seconds"] = round(time.monotonic() - started, 1)
    finally:
        synthesizer.select_library, synthesizer.MAX_LIBRARY_OPS = original_select, original_cap
    return {
        "schema": "lab-ace-ab@1",
        "arm": arm,
        "seed": seed,
        "ace_version": ace.__version__,
        "library_size": len(registry.skills),
        "config": config["name"],
        **result,
    }


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    arms: dict[str, Any] = {}
    for row in rows:
        entry = arms.setdefault(
            row["arm"], {"runs": 0, "learned": 0, "false_accepted": 0, "candidates": 0, "seconds": 0.0}
        )
        entry["runs"] += 1
        for key in ("learned", "false_accepted", "candidates", "seconds"):
            entry[key] += row[key]
    for entry in arms.values():
        entry["learned_per_run"] = round(entry["learned"] / entry["runs"], 3)
    return {"schema": "lab-ace-ab-summary@1", "arms": arms, "rows": rows}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run")
    one.add_argument("--arm", choices=ARMS, required=True)
    one.add_argument("--seed", type=int, required=True)
    one.add_argument("--ledger-dir", type=Path, required=True)
    one.add_argument("--out", type=Path, required=True)
    agg = sub.add_parser("summarize")
    agg.add_argument("rows", type=Path, nargs="+")
    agg.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "run":
        row = run_arm(args.arm, args.seed, args.ledger_dir)
        args.out.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({k: row[k] for k in ("arm", "seed", "learned", "false_accepted", "seconds")}))
    else:
        rows = [json.loads(p.read_text(encoding="utf-8")) for p in args.rows]
        args.out.write_text(json.dumps(summarize(rows), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
