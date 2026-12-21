"""One lab proposer session: choose tasks and strategies, ask Gemini for candidates, write lab submissions.

Runs in a job that holds the Gemini keys and never executes candidate code. Before a candidate is submitted it is
checked against the task policy (one repair request with the error) and against every candidate already accepted
for the task: a known solution is skipped, not benchmarked again. A task whose last ``saturation_window`` executed
records contain no novel acceptance is saturated and not chosen; when every task is saturated the session idles.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import gemini, niches, normalize, solve_tasks, strategy, submission, tasks
from .evidence import Ledger, counts_as_novel

CONFIG = Path(__file__).resolve().parents[1] / "config" / "conductor.json"
PROJECT_SHA_FALLBACK = "0" * 40


def load_config(path: Path = CONFIG) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    expected = {
        "schema",
        "enabled",
        "experiments_per_session",
        "min_gap_minutes",
        "saturation_window",
        "max_requests_per_session",
        "intake_per_project",
        "max_failure_streak",
        "max_sessions_per_24h",
    }
    if data.get("schema") != "lab-conductor@1" or set(data) != expected:
        raise ValueError("bad conductor configuration")
    if not (
        1 <= int(data["experiments_per_session"]) <= 20
        and 0 <= int(data["min_gap_minutes"]) <= 1440
        and 3 <= int(data["saturation_window"]) <= 200
        and 1 <= int(data["max_requests_per_session"]) <= 400
        and 0 <= int(data["intake_per_project"]) <= 50
        and 1 <= int(data["max_failure_streak"]) <= 20
        and 1 <= int(data["max_sessions_per_24h"]) <= 500
    ):
        raise ValueError("conductor configuration out of bounds")
    return data


PARK_MIN_ATTEMPTS = 6
PARK_AFTER_MIN = 60
PARK_HOURS = 24


def _stamp(record: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(str(record["created_at"]).replace("Z", "+00:00"))


def parked_tasks(records: list[dict[str, Any]], now: datetime | None = None) -> set[str]:
    """Tasks the lab generator stops trying for a day (0.14.0): at least ``PARK_MIN_ATTEMPTS`` rejected attempts over
    at least ``PARK_AFTER_MIN`` minutes in the last ``PARK_HOURS`` hours and no acceptance in that time. The
    session moves on to other tasks instead of waiting; the task returns when the old attempts age out of the day."""
    now = now or datetime.now(UTC)
    start = now.timestamp() - PARK_HOURS * 3600
    seen: dict[str, list[float]] = {}
    solved: set[str] = set()
    for record in records:
        try:
            moment = _stamp(record).timestamp()
        except (KeyError, ValueError):
            continue
        if moment < start:
            continue
        task_id = record["task"]["id"]
        if record["verdict"] == "accepted":
            solved.add(task_id)
        elif record["verdict"] == "rejected":
            seen.setdefault(task_id, []).append(moment)
    return {
        t
        for t, times in seen.items()
        if t not in solved and len(times) >= PARK_MIN_ATTEMPTS and max(times) - min(times) >= PARK_AFTER_MIN * 60
    }


def task_table(records: list[dict[str, Any]], window: int, now: datetime | None = None) -> dict[str, dict[str, Any]]:
    table = {
        t: {"attempts": 0, "novel": 0, "recent": [], "saturated": False, "parked": False}
        for t in sorted(tasks.open_ids(records))
    }
    for t in parked_tasks(records, now) & set(table):
        table[t]["parked"] = True
    for record in records:
        row = table.get(record["task"]["id"])
        if row is None or record["verdict"] not in ("accepted", "rejected"):
            continue
        row["attempts"] += 1
        novel = counts_as_novel(record)
        row["novel"] += novel
        row["recent"] = (row["recent"] + [novel])[-window:]
    for row in table.values():
        row["saturated"] = len(row["recent"]) >= window and not any(row["recent"])
    return table


def choose_task(table: dict[str, dict[str, Any]], rng: random.Random) -> str | None:
    open_tasks = [t for t, r in table.items() if not r["saturated"] and not r["parked"]]
    if not open_tasks:
        return None
    draws = {
        t: rng.betavariate(1 + table[t]["novel"], 1 + table[t]["attempts"] - table[t]["novel"]) for t in open_tasks
    }
    return max(draws, key=lambda t: (draws[t], t))


def accepted_sources(records: list[dict[str, Any]], candidates: Path, task_id: str) -> list[tuple[float, str]]:
    """(min median ratio, source) of accepted candidates whose source is stored, best first, one per digest."""
    found: dict[str, tuple[float, str]] = {}
    for record in records:
        if record["verdict"] != "accepted" or record["task"]["id"] != task_id:
            continue
        digest = record["candidate"]["sha256"]
        path = candidates / task_id / f"{digest}.py"
        if digest in found or not path.is_file():
            continue
        source = path.read_text(encoding="utf-8")
        if hashlib.sha256(source.encode()).hexdigest() == digest:
            found[digest] = (float((record.get("benchmark") or {}).get("min_median_ratio", 0.0)), source)
    return sorted(found.values(), key=lambda item: -item[0])


def contract(task: tasks.Task) -> str:
    if task.kind == "solve":
        examples = "; ".join(f"{e['input']} -> {e['output']}" for e in task.examples()[:3])
        return (
            f"Write exactly one Python function {task.function}(values) that is correct on every input. "
            f"{solve_tasks.RULES} Examples: {examples}. Return only the Python source, no explanation."
        )
    methods = ", ".join(f"{o}.{a}" for o, a in sorted(task.policy.methods)) or "none"
    return (
        f"Write exactly one Python function {task.function}(values) with the same results as the baseline. "
        f"Allowed identifiers: {', '.join(sorted(task.policy.names))}. Allowed calls: "
        f"{', '.join(sorted(task.policy.calls))} and the methods {methods}. No imports, no helper functions, no "
        "other names. Allowed syntax: def, assignment, for, if/else, the comparison `not in`, calls, list "
        "literals, subscripts, return. No other comparisons, no and/or, no arithmetic, no while, no "
        "comprehensions, no lambda. Return only the Python source, no explanation."
    )


def build_prompt(task: tasks.Task, genome: dict[str, Any], known: list[tuple[float, str]], rng: random.Random) -> str:
    style = strategy.STYLE_TEXT[genome["style"]]
    if task.kind == "solve":
        style = style.replace("faster", "correct").replace("Make the function", "Implement the function")
    parts = [
        f"Task: {task.description}",
        style,
        contract(task),
        ("Signature:\n" if task.kind == "solve" else "Baseline (slow):\n") + task.baseline_source(),
    ]
    shown: list[str] = []
    archive = niches.elites(known)  # one elite per structural niche
    if known and genome["parent"] != "none":
        parent = known[0][1] if genome["parent"] == "best" else rng.choice(sorted(archive.values()))[1]
        parts.append("Parent implementation (already accepted):\n" + parent)
        shown.append(parent)
    others = [s for _, s in sorted(archive.values(), reverse=True) if s not in shown]  # inspirations from other niches
    for source in others[: genome["inspirations"]]:
        parts.append(f"Accepted implementation from another structural niche ({niches.niche(source)}):\n" + source)
        shown.append(source)
    if known:
        parts.append(
            f"{len(known)} implementations are already accepted for this task. A candidate with the same "
            "structure as any of them (only names or formatting changed) is worthless. Occupied niches: "
            + "; ".join(sorted(archive))
            + ". A correct candidate in a new niche is most valuable."
        )
    return "\n\n".join(parts)


def forecast(records: list[dict[str, Any]], task_id: str, strategy_id: str) -> float:
    """The proposer's own acceptance forecast: Laplace rate of its executed records on this task with this
    strategy, or on this task when the strategy has fewer than three there (self-model probe, 0.7.0)."""
    mine = [
        r
        for r in records
        if r["task"]["id"] == task_id
        and r["verdict"] in ("accepted", "rejected")
        and (r.get("generator") or {}).get("name") == "lab-proposer"
    ]
    narrow = [r for r in mine if ((r.get("generator") or {}).get("strategy") or {}).get("id") == strategy_id]
    pool = narrow if len(narrow) >= 3 else mine
    accepted = sum(r["verdict"] == "accepted" for r in pool)
    return round((1 + accepted) / (2 + len(pool)), 4)


def run_session(
    ledger_dir: Path,
    out: Path,
    session_id: str,
    client: gemini.Client,
    config: dict[str, Any],
    project_sha: str = PROJECT_SHA_FALLBACK,
) -> dict[str, Any]:
    ledger_path = ledger_dir / "evidence.jsonl"
    records = list(Ledger(ledger_path).records()) if ledger_path.exists() else []
    rng = random.Random(int(hashlib.sha256(f"{session_id}:{len(records)}".encode()).hexdigest()[:16], 16))
    table = task_table(records, int(config["saturation_window"]))
    strategies = strategy.stats(records)
    out.mkdir(parents=True, exist_ok=True)
    log: dict[str, Any] = {
        "schema": "lab-session@1",
        "session_id": session_id,
        "lab_version": _version(),
        "started_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "experiments": [],
        "saturated_tasks": sorted(t for t, r in table.items() if r["saturated"]),
        "parked_tasks": sorted(t for t, r in table.items() if r["parked"]),
        "idle": False,
    }
    submitted: set[str] = set()
    for index in range(int(config["experiments_per_session"])):
        if client.usage["requests"] >= int(config["max_requests_per_session"]):
            log["stopped"] = "session request budget reached"
            break
        task_id = choose_task(table, rng)
        if task_id is None:
            log["idle"] = True
            break
        task = tasks.get(task_id)
        chosen = strategy.choose(strategies, rng)
        known = accepted_sources(records, ledger_dir / "candidates", task_id)
        prompt = build_prompt(task, chosen["genome"], known, rng)
        item: dict[str, Any] = {"task": task_id, "strategy": chosen["id"], "how": chosen["how"]}
        before = {"requests": client.usage["requests"], "tokens": client.usage["tokens"]}
        started = time.monotonic()
        try:
            source = client.complete(prompt, offset=index + len(records))
            try:
                tasks.check_source(source, task)
            except tasks.PolicyError as error:
                item["repaired"] = str(error)
                source = client.complete(
                    prompt + f"\n\nYour previous answer broke the rules: {error}. Fix it.",
                    offset=index + len(records) + 1,
                )
        except gemini.GeminiError as error:
            item["outcome"] = f"model_error:{error.kind}"
            log["experiments"].append(item)
            if error.kind == "stop":
                break
            continue
        digest = hashlib.sha256(source.encode()).hexdigest()
        structure = normalize.structure_digest(source)
        known_structures = {normalize.structure_digest(s) for _, s in known}
        if ledger_path.exists():
            known_structures |= Ledger(ledger_path).accepted_structures(task_id)
        if structure in known_structures or structure in submitted:
            item["outcome"] = "duplicate_skipped"
            log["experiments"].append(item)
            continue
        submitted.add(structure)
        cost = {
            "requests": client.usage["requests"] - before["requests"],
            "tokens": client.usage["tokens"] - before["tokens"],
            "seconds": round(time.monotonic() - started, 2),
        }
        document = {
            "schema": submission.SCHEMA,
            "project": "lab",
            "project_sha": project_sha,
            "task": task_id,
            "source": source,
            "prediction": {"p_accept": forecast(records, task_id, chosen["id"])},
            "generator": {
                "kind": "model",
                "name": "lab-proposer",
                "session": session_id,
                "cost": cost,
                "strategy": {"id": chosen["id"], "genome": chosen["genome"]},
            },
        }
        submission.parse(document)
        (out / f"submission-{index:02d}.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        item["outcome"] = "submitted"
        item["candidate_sha256"] = digest
        log["experiments"].append(item)
    log["usage"] = dict(client.usage)
    (out / "session.json").write_text(json.dumps(log, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return log


def _version() -> str:
    from . import __version__

    return __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--project-sha", default=PROJECT_SHA_FALLBACK)
    args = parser.parse_args(argv)
    config = load_config()
    if not config["enabled"]:
        print("conductor disabled")
        return 0
    log = run_session(args.ledger_dir, args.out, args.session_id, gemini.Client(), config, args.project_sha)
    print(json.dumps({k: log.get(k) for k in ("idle", "usage", "saturated_tasks")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
