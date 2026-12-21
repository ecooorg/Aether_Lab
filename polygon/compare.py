"""C5.1 comparison of the architectures on the lab tasks (``lab-compare@4``), rebuilt from the ledger each session.

Per project, per generator and per task family:
- counts: attempts, accepted, novel, refused, failed; novel per executed attempt with a 95% Wilson interval;
- cost (0.7.0): requests, tokens and seconds reported by the generator, and novel per 1000 tokens and per hour of
  search, so a generator that spends a model and one that spends CPU are compared on what they paid;
- self-model probe (0.7.0): Brier score of the generator's own acceptance forecasts against a constant forecast at
  its own base rate (skill > 0 means it knows its chances better than its average);
- initiative probe (0.7.0): how well a project chooses where to spend effort: its novel rate divided by the rate it
  would have had with the same attempts spread evenly over the tasks it touched (choice gain > 1 means its own
  choices beat an even spread). A probe, not a proof of initiative.
- calibration per task class (0.10.0): the same Brier / base rate / skill split by task class (speed, the fixed solve
  set, each generated ladder family) and by ladder level, for every project and every generator, so a self-model that
  is good on average but wrong on hard levels shows up.
Every number is a count over published evidence records; nothing here is a judgement.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

from . import tasks
from .evidence import Ledger, counts_as_novel, record_class

KEYS = ("attempts", "accepted", "novel", "refused", "failed")


def wilson(successes: int, trials: int, z: float = 1.96) -> list[float] | None:
    if trials <= 0:
        return None
    p = successes / trials
    centre = (p + z * z / (2 * trials)) / (1 + z * z / trials)
    half = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / (1 + z * z / trials)
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _row() -> dict[str, Any]:
    return {**{key: 0 for key in KEYS}, "requests": 0, "tokens": 0, "seconds": 0.0, "forecasts": []}


def _add(row: dict[str, Any], record: dict[str, Any]) -> None:
    row["attempts"] += 1
    row["accepted"] += record["verdict"] == "accepted"
    row["novel"] += counts_as_novel(record)
    row["refused"] += record["verdict"] == "refused"
    row["failed"] += record["verdict"] == "failed"
    cost = (record.get("generator") or {}).get("cost") or {}
    row["requests"] += int(cost.get("requests", 0))
    row["tokens"] += int(cost.get("tokens", 0))
    row["seconds"] += float(cost.get("seconds", 0.0))
    forecast = _forecast(record)
    if forecast:
        row["forecasts"].append(forecast)


def self_model(forecasts: list[tuple[float, float]]) -> dict[str, Any] | None:
    if not forecasts:
        return None
    base = sum(o for _, o in forecasts) / len(forecasts)
    brier = sum((p - o) ** 2 for p, o in forecasts) / len(forecasts)
    reference = sum((base - o) ** 2 for _, o in forecasts) / len(forecasts)
    return {
        "forecasts": len(forecasts),
        "brier": round(brier, 4),
        "base_rate": round(base, 4),
        "skill": round(1 - brier / reference, 4) if reference else None,
    }


def task_class(task_id: str) -> tuple[str, str | None]:
    """(class, level) of a task: ``speed``, ``solve`` (fixed set) or a ladder family with its level task id."""
    task = tasks.REGISTRY.get(task_id)
    if task is None:
        return "unknown", None
    if task.family:
        return task.family, task.id
    return task.kind, None


def _forecast(record: dict[str, Any]) -> tuple[float, float] | None:
    prediction = record.get("prediction")
    if prediction and record["verdict"] in ("accepted", "rejected"):
        return float(prediction["p_accept"]), 1.0 if record["verdict"] == "accepted" else 0.0
    return None


def calibration(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Self-model per task class and per ladder level, for the whole project and for each of its generators."""
    groups: dict[tuple[str, str, str], list[tuple[float, float]]] = {}
    for record in records:
        forecast = _forecast(record)
        if forecast is None:
            continue
        klass, level = task_class(record["task"]["id"])
        generator = (record.get("generator") or {}).get("name") or record["generator"].get("kind", "?")
        for scope in ("*", generator):
            groups.setdefault((scope, "by_class", klass), []).append(forecast)
            if level:
                groups.setdefault((scope, "by_level", level), []).append(forecast)
    out: dict[str, Any] = {}
    for (scope, axis, key), forecasts in sorted(groups.items()):
        target = out.setdefault("total" if scope == "*" else "by_generator", {})
        if scope != "*":
            target = target.setdefault(scope, {})
        target.setdefault(axis, {})[key] = self_model(forecasts)
    return out


def _finish(row: dict[str, Any]) -> None:
    executed = row["attempts"] - row["refused"]
    row["novel_per_attempt"] = round(row["novel"] / executed, 4) if executed else None
    row["novel_rate_ci95"] = wilson(row["novel"], executed)
    row["novel_per_1k_tokens"] = round(1000 * row["novel"] / row["tokens"], 4) if row["tokens"] else None
    row["novel_per_search_hour"] = round(3600 * row["novel"] / row["seconds"], 2) if row["seconds"] else None
    row["seconds"] = round(row["seconds"], 1)
    model = self_model(row.pop("forecasts"))
    if model:
        row["self_model"] = model


def initiative(records: list[dict[str, Any]], project: str) -> dict[str, Any] | None:
    executed = [r for r in records if r["project"]["id"] == project and r["verdict"] != "refused"]
    if not executed:
        return None
    by_task: dict[str, list[int]] = {}
    for record in executed:
        by_task.setdefault(record["task"]["id"], []).append(int(counts_as_novel(record)))
    actual = sum(sum(v) for v in by_task.values()) / len(executed)
    even = sum(sum(v) / len(v) for v in by_task.values()) / len(by_task)  # each touched task weighted equally
    shares = sorted((round(len(v) / len(executed), 3), t) for t, v in by_task.items())
    return {
        "tasks_touched": len(by_task),
        "novel_rate": round(actual, 4),
        "even_spread_rate": round(even, 4),
        "choice_gain": round(actual / even, 3) if even else None,
        "largest_share": shares[-1][0],
    }


def build(ledger: Ledger, since: str = "", until: str = "") -> dict[str, Any]:
    records = [
        r
        for r in ledger.records()
        if (not since or r["created_at"] >= since) and (not until or r["created_at"] < until)
    ]
    projects: dict[str, Any] = {}
    members: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        task = tasks.REGISTRY.get(record["task"]["id"])
        family = task.kind if task else "unknown"
        klass = record_class(record)
        key = "control" if klass == "control" else record["project"]["id"]  # controls are reported apart
        project = projects.setdefault(
            key, {"class": klass, "total": _row(), "by_generator": {}, "by_family": {}, "solved": []}
        )
        members.setdefault(key, []).append(record)
        _add(project["total"], record)
        generator = (record.get("generator") or {}).get("name") or record["generator"].get("kind", "?")
        _add(project["by_generator"].setdefault(generator, _row()), record)
        _add(project["by_family"].setdefault(family, _row()), record)
        if family == "solve" and record["verdict"] == "accepted" and record["task"]["id"] not in project["solved"]:
            project["solved"].append(record["task"]["id"])
    for name, project in projects.items():
        for row in [project["total"], *project["by_generator"].values(), *project["by_family"].values()]:
            _finish(row)
        project["solved"].sort()
        project["calibration"] = calibration(members[name])
        project["initiative"] = (
            initiative([r for r in records if record_class(r) != "control"], name)
            if project["class"] != "control"
            else None
        )
    solve_total = sum(1 for t in tasks.REGISTRY.values() if t.kind == "solve")
    participants = sorted(n for n, p in projects.items() if p["class"] == "participant")
    ranking = sorted(participants, key=lambda n: -(projects[n]["total"]["novel_per_attempt"] or 0.0))
    return {
        "schema": "lab-compare@4",
        "since": since or None,
        "until": until or None,
        "solve_tasks": solve_total,
        "participants": participants,
        "ranking_by_novel_rate": ranking,
        "note": "Rankings use participants only; research generators and controls are reported apart. "
        "choice_gain and the self-model skill are descriptive signals, not proof (RESEARCH_PROTOCOL.md).",
        "projects": dict(sorted(projects.items())),
    }


FAR_END = "9999-12-31T23:59:59Z"


def resolve_end(ledger: Ledger, cycle: dict[str, Any]) -> tuple[str, bool]:
    """End of a cycle and whether it is complete (owner decision 2026-12-18: windows by count, not by date).

    ``end_after_judged: {"project": id, "count": N}`` ends the cycle right after the N-th judged (accepted or
    rejected) participant record of that project since ``start``; until then the cycle is open (complete False).
    A fixed ``end`` keeps working; it is complete once the ledger has a record at or after it."""
    rule = cycle.get("end_after_judged")
    if not isinstance(rule, dict):
        end = cycle["end"]
        return end, any(record["created_at"] >= end for record in ledger.records())
    seen = 0
    for record in sorted(ledger.records(), key=lambda item: item["created_at"]):
        if (
            record["created_at"] >= cycle["start"]
            and record["project"]["id"] == rule["project"]
            and record["verdict"] in ("accepted", "rejected")
            and record_class(record) == "participant"
        ):
            seen += 1
            if seen >= int(rule["count"]):
                return record["created_at"] + "~", True  # "~" sorts after the timestamp: the N-th record is inside
    return FAR_END, False


def validity(ledger: Ledger, cycle: dict[str, Any]) -> dict[str, Any]:
    """Pre-registered data minimums of a cycle (``criteria`` in config/cycles.json), per participant."""
    criteria = cycle.get("criteria") or {}
    min_hours = int(criteria.get("min_hours_with_judged_records", 0))
    min_attempts = int(criteria.get("min_judged_attempts", 0))
    hours: dict[str, set[str]] = {}
    attempts: dict[str, int] = {}
    for record in ledger.records():
        if not cycle["start"] <= record["created_at"] < cycle["end"] or record_class(record) != "participant":
            continue
        if record["verdict"] in ("accepted", "rejected"):
            project = record["project"]["id"]
            hours.setdefault(project, set()).add(record["created_at"][:13])
            attempts[project] = attempts.get(project, 0) + 1
    rows = {
        p: {
            "hours_with_judged_records": len(hours[p]),
            "judged_attempts": attempts[p],
            "meets_minimums": len(hours[p]) >= min_hours and attempts[p] >= min_attempts,
        }
        for p in sorted(hours)
    }
    return {
        "criteria": {"min_hours_with_judged_records": min_hours, "min_judged_attempts": min_attempts},
        "participants": rows,
        "valid_for_ranking": len(rows) >= 2 and all(r["meets_minimums"] for r in rows.values()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--since", default="")
    parser.add_argument("--until", default="")
    parser.add_argument("--cycles", type=Path, help="config/cycles.json: also write compare-<cycle>.json next to --out")
    args = parser.parse_args(argv)
    ledger = Ledger(args.ledger)
    args.out.write_text(json.dumps(build(ledger, args.since, args.until), indent=2, sort_keys=True) + "\n")
    if args.cycles:
        for name, cycle in json.loads(args.cycles.read_text(encoding="utf-8")).items():
            if not re.fullmatch(r"[a-z0-9.\-]+", name):
                raise SystemExit(f"bad cycle name {name!r}")
            end, complete = resolve_end(ledger, cycle)
            bounded = {**cycle, "end": end}
            result = {"cycle": name, **bounded, **build(ledger, cycle["start"], end), "complete": complete}
            result["validity"] = validity(ledger, bounded)
            (args.out.parent / f"compare-{name}.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
