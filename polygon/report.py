"""Human-readable lab report (``REPORT.md`` on lab-ledger), rebuilt every session from status and comparison data.

Readable in the GitHub app on a phone or tablet: per project the counts, novelty rate with its interval, cost, the
self-model and initiative probes, the self-model per task class and ladder level, solved solve tasks and the open
ladder levels.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _fmt(value: object) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        return f"{value:.3f}".rstrip("0").rstrip(".")
    if isinstance(value, list):
        return "[" + ", ".join(_fmt(v) for v in value) + "]"
    return str(value)


def render(status: dict[str, Any], compare: dict[str, Any], tasks: dict[str, Any] | None = None) -> str:
    lines = [
        "# Aether Lab report",
        "",
        f"Lab {status.get('lab_version')} · {status.get('generated_at')} · {status.get('records')} evidence "
        f"records (chain head `{str(status.get('head', ''))[:12]}`).",
        "",
        "## Projects",
        "",
        "| Project | Class | Attempts | Accepted | Novel | Novel rate (95% CI) | Novel / 1k tokens | "
        "Self-model skill | Choice gain | Solved solve tasks |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, project in compare.get("projects", {}).items():
        total = project["total"]
        skill = (total.get("self_model") or {}).get("skill")
        gain = (project.get("initiative") or {}).get("choice_gain")
        lines.append(
            f"| {name} | {project.get('class', '')} | {total['attempts']} | {total['accepted']} | "
            f"{total['novel']} | "
            f"{_fmt(total.get('novel_per_attempt'))} {_fmt(total.get('novel_rate_ci95'))} | "
            f"{_fmt(total.get('novel_per_1k_tokens'))} | {_fmt(skill)} | {_fmt(gain)} | "
            f"{len(project.get('solved', []))}/{compare.get('solve_tasks')} |"
        )
    ranking = ", ".join(compare.get("ranking_by_novel_rate", [])) or "none yet"
    lines += [
        "",
        f"Participant ranking by novel rate: {ranking} (participants only; research generators and controls "
        "are reported apart).",
        "",
        "## Generators",
        "",
        "| Project | Generator | Attempts | Novel | Novel rate | Tokens | Seconds |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, project in compare.get("projects", {}).items():
        for generator, row in sorted(project.get("by_generator", {}).items()):
            lines.append(
                f"| {name} | {generator} | {row['attempts']} | {row['novel']} | "
                f"{_fmt(row.get('novel_per_attempt'))} | {row['tokens']} | {_fmt(row['seconds'])} |"
            )
    calibration_rows = []
    for name, project in compare.get("projects", {}).items():
        calib = project.get("calibration") or {}
        scopes = [("all", calib.get("total") or {})] + sorted((calib.get("by_generator") or {}).items())
        for generator, scope in scopes:
            for axis in ("by_class", "by_level"):
                for key, model in sorted((scope.get(axis) or {}).items()):
                    if model:
                        calibration_rows.append(
                            f"| {name} | {generator} | {key} | {model['forecasts']} | {_fmt(model['brier'])} | "
                            f"{_fmt(model['base_rate'])} | {_fmt(model.get('skill'))} |"
                        )
    if calibration_rows:
        lines += [
            "",
            "## Self-model calibration by task class and ladder level",
            "",
            "| Project | Generator | Class or level | Forecasts | Brier | Base rate | Skill |",
            "|---|---|---|---|---|---|---|",
            *calibration_rows,
        ]
    if tasks is not None:
        open_ids = sorted(tasks.get("tasks", {}))
        lines += [
            "",
            "## Tasks",
            "",
            f"{len(open_ids)} open, {tasks.get('locked_levels', 0)} ladder levels locked: "
            + ", ".join(f"`{t}`" for t in open_ids),
        ]
    lines += [
        "",
        "Definitions: novel = first acceptance of a candidate structure (speed tasks) or of a project on a "
        "task (solve tasks); self-model skill = 1 − Brier / Brier of a constant forecast at the generator's own "
        "base rate; choice gain = novel rate / rate with the same attempts spread evenly over the touched tasks.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", type=Path, required=True)
    parser.add_argument("--compare", type=Path, required=True)
    parser.add_argument("--tasks", type=Path, default=None)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    tasks = json.loads(args.tasks.read_text()) if args.tasks and args.tasks.exists() else None
    text = render(json.loads(args.status.read_text()), json.loads(args.compare.read_text()), tasks)
    args.out.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
