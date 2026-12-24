"""Evolution exam: does a twin candidate do its agent's work better than the twin it started from?

Owner decision 2026-12-24: candidate code may be executed for this evaluation only, inside disposable containers
without network, secrets or write access. All scoring happens here, outside the containers.

Every run draws new hidden tasks (``exam_tasks``), so a candidate cannot be tuned to them and repeating the exam is a
new exam. Both trees get the same tasks; only the per-task differences count. A component is better when a sign-flip
permutation test says so on two independent task sets; one component must be better and none worse.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import random
import statistics
import subprocess
import sys
import tarfile
import tempfile
import threading
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import exam_tasks  # noqa: E402
from evaluate_candidate import tree_digest, validate  # noqa: E402

from polygon import tasks as lab_tasks  # noqa: E402

EXAM_VERSION = "agent-exam-v2"
IMAGE = os.environ.get("BEHAVIOR_IMAGE", "python:3.12-slim")
STAGES = ("screen", "confirm")
FAMILIES = {"twin_genesis": "genesis", "twin_revers": "reverse"}
# component -> (tasks per stage, smallest mean gain worth having, one-sided p for "better")
# "solving" pools the two kinds of list problem, one ability; each kind alone can only veto (p 0 is never reached)
COMPONENTS = {
    "genesis": {"solving": (200, 0.02, 0.02), "families": (100, 0.02, 0.0), "composed": (100, 0.02, 0.0),
                "parents": (200, 0.003, 0.02)},
    # the real history is not new in every run, so it must convince more clearly
    "reverse": {"choice": (40, 0.01, 0.02), "archives": (120, 0.002, 0.02), "history": (0, 0.005, 0.005)},
}
WORSE_P = 0.05
FLIPS = 20000
BLOCK = 10  # consecutive real records averaged into one paired value
TIMEOUT_SECONDS = 1200
MAX_LINE = 65536


class Broken(RuntimeError):
    """The measured tree failed to answer or answered nonsense."""


def container(script: Path, name: str, tree: Path | None = None) -> list[str]:
    mounts = ["-v", f"{script.resolve()}:/run.py:ro"]
    if tree is not None:
        mounts += ["-v", f"{tree.resolve()}:/tree:ro"]
    return [
        "docker", "run", "--rm", "-i", "--name", name, "--network", "none", "--read-only",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "65534:65534",
        "--pids-limit", "64", "--memory", "768m", "--memory-swap", "768m", "--cpus", "1",
        "--ipc", "none", "--log-driver", "none", *mounts, IMAGE, "python", "-I", "-B", "/run.py",
    ]


def probe(tree: Path) -> None:
    command = container(HERE / "behavior_probe.py", f"probe-{uuid.uuid4().hex}", tree)
    done = subprocess.run(command, check=False, capture_output=True, text=True, timeout=300)
    if done.returncode != 0 or done.stdout.strip() != "isolated":
        raise RuntimeError(f"isolation_probe_failed:{done.stdout.strip()[:300]}{done.stderr[-300:]}")


class Session:
    """A line protocol with one contained process."""

    def __init__(self, command: list[str], kill: list[str] | None = None):
        self.process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        )
        self.kill = kill
        self.timer = threading.Timer(TIMEOUT_SECONDS, self.stop)
        self.timer.start()

    def stop(self) -> None:
        if self.kill:
            subprocess.run(self.kill, check=False, capture_output=True)
        self.process.kill()

    def tell(self, message: dict) -> None:
        try:
            self.process.stdin.write(json.dumps(message) + "\n")
        except (OSError, ValueError) as error:
            raise Broken("process_ended") from error

    def ask(self, message: dict) -> dict:
        self.tell(message)
        try:
            self.process.stdin.flush()
            line = self.process.stdout.readline(MAX_LINE)
            made = json.loads(line) if line.endswith("\n") else None
        except (OSError, ValueError) as error:
            raise Broken("no_answer") from error
        if not isinstance(made, dict):
            raise Broken("no_answer")
        return made

    def __enter__(self) -> Session:
        return self

    def __exit__(self, *_: object) -> None:
        self.timer.cancel()
        self.stop()
        self.process.wait()
        for stream in (self.process.stdin, self.process.stdout):
            with contextlib.suppress(OSError):
                stream.close()


def contained(script: str, tree: Path | None = None) -> Session:
    name = f"behavior-{uuid.uuid4().hex}"
    return Session(container(HERE / script, name, tree), ["docker", "kill", name])


def _value(answer: dict, key: str) -> object:
    if "error" in answer or key not in answer:
        raise Broken(str(answer.get("error", f"missing_{key}"))[:200])
    return answer[key]


def _chance(answer: dict, key: str) -> float:
    value = _value(answer, key)
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise Broken("prediction_out_of_range")
    return float(value)


# ---------------------------------------------------------------- one value per task, higher is better


def solve_values(agent: Session, judge: Session, seed: bytes, stage: str, kind: str, count: int) -> list[float]:
    """1, 1/2 or 1/3 for the place of the first correct program among the three offered, else 0."""
    values = []
    for index in range(count):
        item = exam_tasks.solve_task(seed, stage, kind, index)
        sources = _value(agent.ask({"solve": item["public"]}), "sources")
        if not isinstance(sources, list):
            raise Broken("sources_not_a_list")
        value = 0.0
        for place, source in enumerate(sources[:3], start=1):
            try:
                lab_tasks.check_source(source, item["task"])
            except (lab_tasks.PolicyError, TypeError, AttributeError, RecursionError):
                continue
            made = judge.ask({"source": source, "function": item["task"].function, "inputs": item["inputs"]})
            if made.get("outputs") == item["answers"]:
                value = 1.0 / place
                break
        values.append(value)
    return values


def parent_values(agent: Session, seed: bytes, stage: str, count: int) -> list[float]:
    values = []
    for task in exam_tasks.populations(seed, stage, count):
        chosen = _value(agent.ask({"population": task["population"]}), "chosen")
        if type(chosen) is not int or not 0 <= chosen < len(task["population"]):
            raise Broken("choice_out_of_range")
        values.append(task["hidden_value"][chosen])
    return values


def archive_values(agent: Session, seed: bytes, stage: str, count: int) -> list[float]:
    values = []
    for task in exam_tasks.archives(seed, stage, count):
        agent.tell({"reset": True})
        loss, asked = 0.0, 0
        for item in task["history"]:
            if asked or item is not task["history"][0]:
                features = item["features"]
                made = agent.ask({"ask": [features["target"], features["metric_id"]]})
                actual = 1.0 if item["status"] == "test_validated" else 0.0
                loss += (_chance(made, "p") - actual) ** 2 + abs(_chance(made, "fitness") - features["fitness"])
                asked += 1
            agent.tell({"seen": item})
        values.append(-loss / asked)
    return values


def world_record(task_id: str, number: int, accepted: bool | None, novel: bool, when: datetime) -> dict:
    verdict = "pending" if accepted is None else "accepted" if accepted else "rejected"
    return {
        "id": f"w{number}", "project": {"id": "aether_reverse"}, "task": {"id": task_id}, "verdict": verdict,
        "novel": novel, "reasons": [] if accepted else ["correctness: 1 hidden inputs differ"],
        "created_at": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "candidate": {"sha256": f"{number:064d}"},
        "prediction": {"p_accept": 0.5}, "generator": {"cost": {"tokens": 1500}},
    }


def choice_values(agent: Session, seed: bytes, stage: str, count: int) -> list[float]:
    """Share of submissions that were accepted and new, when the twin picks every task."""
    values, start = [], datetime.now(UTC) - timedelta(hours=exam_tasks.World.BATCHES)
    for index in range(count):
        world = exam_tasks.World(seed, stage, index)
        agent.tell({"world": world.tasks})
        judged: list[dict] = []
        waiting: list[dict] = []
        worth = number = 0
        for batch in range(world.BATCHES):
            sent: list[dict] = []
            when = start + timedelta(hours=batch)
            for _ in range(world.BATCH):
                number += 1
                open_rows = [{**row, "verdict": "pending", "novel": False, "reasons": []} for row in waiting + sent]
                made = agent.ask({"choose": judged + open_rows, "seed": index * 1000 + number})
                task_id = _value(made, "task")
                if task_id is None:  # an idle slot is worth nothing, but is not a failure
                    world.rng.random(), world.rng.random()
                    continue
                if task_id not in world.tasks:
                    raise Broken("unknown_task")
                accepted, novel = world.judge(task_id)
                worth += novel
                sent.append(world_record(task_id, number, accepted, novel, when))
            judged, waiting = judged + waiting, sent
        values.append(worth / (world.BATCHES * world.BATCH))
    return values


def history_values(agent: Session, ledger: tuple[dict, list[dict]], half: int) -> list[float]:
    """Forecast quality on Reverse's own real submissions in time order; the two stages take alternate blocks."""
    offered, records = ledger
    agent.tell({"world": offered})
    losses = []
    for record in records:
        actual = 1.0 if record["verdict"] == "accepted" else 0.0
        losses.append((_chance(agent.ask({"forecast": record["task"]["id"]}), "p") - actual) ** 2)
        agent.tell({"record": record})
    blocks = [losses[i : i + BLOCK] for i in range(0, len(losses) - BLOCK + 1, BLOCK)]
    return [-statistics.fmean(block) for block in blocks[half::2]]


def measure(tree: Path, family: str, seed: bytes, stage: str, ledger: tuple[dict, list[dict]] | None = None,
            open_session: Callable[..., Session] = contained) -> dict[str, list[float]]:
    sizes = {name: row[0] for name, row in COMPONENTS[family].items()}
    with open_session("behavior_child.py", tree) as agent:
        agent.tell({"family": family})
        if family == "genesis":
            with open_session("judge_child.py") as judge:
                kinds = {k: solve_values(agent, judge, seed, stage, k, sizes[k]) for k in ("families", "composed")}
                return {**kinds, "solving": kinds["families"] + kinds["composed"],
                        "parents": parent_values(agent, seed, stage, sizes["parents"])}
        made = {
            "choice": choice_values(agent, seed, stage, sizes["choice"]),
            "archives": archive_values(agent, seed, stage, sizes["archives"]),
        }
        if ledger is not None:
            made["history"] = history_values(agent, ledger, STAGES.index(stage))
        return made


# ---------------------------------------------------------------- the decision


def flip_p(differences: list[float], seed: int = 1) -> float:
    """One-sided p of a mean this high if every difference were as likely negative; 1 when nothing differs."""
    moved = [d for d in differences if d]
    total = math.fsum(moved)
    if not moved or total <= 0:
        return 1.0
    if len(moved) <= 14:
        sums = [0.0]
        for d in moved:
            sums = [s + e for s in sums for e in (d, -d)]
        return sum(s >= total - 1e-12 for s in sums) / len(sums)
    rng = random.Random(seed)
    hits = sum(math.fsum(d if rng.random() < 0.5 else -d for d in moved) >= total - 1e-12 for _ in range(FLIPS))
    return (hits + 1) / (FLIPS + 1)


def compare_values(family: str, stages: dict[str, tuple[dict, dict]]) -> dict:
    """The verdict from per-task values: {stage: (baseline, candidate)}."""
    components: dict[str, dict] = {}
    for name, (_, smallest, level) in COMPONENTS[family].items():
        rows = {}
        for stage, (base, new) in stages.items():
            if name not in base or name not in new:
                continue
            gains = [n - b for b, n in zip(base[name], new[name], strict=True)]
            rows[stage] = {
                "tasks": len(gains), "baseline": statistics.fmean(base[name]), "candidate": statistics.fmean(new[name]),
                "gain": statistics.fmean(gains), "p_better": flip_p(gains), "p_worse": flip_p([-g for g in gains]),
            }
        if not rows:
            continue
        better = len(rows) == len(STAGES) and all(
            r["p_better"] <= level and r["gain"] >= smallest for r in rows.values())
        worse = any(r["p_worse"] <= WORSE_P for r in rows.values())
        components[name] = {"verdict": "better" if better else "worse" if worse else "same", "stages": rows}
    verdicts = {row["verdict"] for row in components.values()}
    status = "IMPROVED" if "better" in verdicts and "worse" not in verdicts else "NOT_IMPROVED"
    return {"status": status, "family": family, "exam": EXAM_VERSION, "components": components}


def compare(baseline: Path, candidate: Path, family: str, seed: bytes, ledger: tuple | None = None,
            run: Callable[..., dict[str, list[float]]] = measure) -> dict:
    """Both trees sit the same exam at the same time. The second stage is skipped when the first shows no gain."""
    done: dict[str, tuple[dict, dict]] = {}
    for stage in STAGES:
        with ThreadPoolExecutor(2) as pool:
            jobs = {name: pool.submit(run, tree, family, seed, stage, ledger)
                    for name, tree in (("baseline", baseline), ("candidate", candidate))}
        failed = {name: str(job.exception())[:300] for name, job in jobs.items() if job.exception()}
        if failed:
            return {"status": "REJECTED", "reason": "evaluation_failed", "failed": failed, "exam": EXAM_VERSION}
        done[stage] = (jobs["baseline"].result(), jobs["candidate"].result())
        rows = compare_values(family, done)["components"].values()
        levels = {name: row[2] for name, row in COMPONENTS[family].items()}
        if stage == STAGES[0] and not any(
            row["stages"][stage]["p_better"] <= max(levels.values()) for row in rows
        ):
            break
    return compare_values(family, done)


ALREADY_JUDGED = "candidate_was_already_judged"


def manifest_tree(twin: Path) -> str:
    """Tree digest of the files a twin manifest lists, as candidates bind to it."""
    manifest = json.loads((twin / "MANIFEST.json").read_text(encoding="utf-8"))
    return tree_digest({
        row["path"]: hashlib.sha256((twin / row["path"]).read_bytes()).hexdigest() for row in manifest["files"]
    })


def verdict(candidate: Path, proposal: Path, baseline: Path, seed: bytes, ledger: tuple | None = None,
            run: Callable[..., dict[str, list[float]]] = measure, judged: Path | None = None) -> dict:
    static = validate(candidate, proposal)  # nothing runs unless the static checks pass
    if manifest_tree(baseline) != static["parent_tree_sha256"]:
        raise ValueError("baseline_is_not_the_candidate_parent")
    if judged is not None and (judged / f"{static['candidate_tree_sha256']}.json").is_file():
        raise ValueError(ALREADY_JUDGED)  # a second exam would only be a second chance
    result = compare(baseline, candidate, FAMILIES[static["twin"]], seed, ledger, run)
    keys = ("twin", "task_id", "package_id", "parent_tree_sha256", "candidate_tree_sha256")
    return {"schema": "lab-siie-behavior-verdict@1", **{key: static[key] for key in keys}, **result}


def before_promotion(repository: Path, twin: str, parent_tree: str, out: Path) -> Path:
    """The twin as it was before the promotion: the newest version on main with the parent's tree digest."""
    git = ["git", "-C", str(repository)]
    log = subprocess.run([*git, "log", "--format=%H", "--", f"{twin}/MANIFEST.json"], check=True, capture_output=True)
    for commit in log.stdout.decode().split():
        shown = subprocess.run([*git, "show", f"{commit}:{twin}/MANIFEST.json"], check=False, capture_output=True)
        if shown.returncode:
            continue
        rows = {row["path"]: row["sha256"] for row in json.loads(shown.stdout)["files"]}
        if tree_digest(rows) == parent_tree:
            packed = subprocess.run([*git, "archive", commit, twin], check=True, capture_output=True).stdout
            with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
                archive.extractall(out, filter="data")
            if manifest_tree(out / twin) != parent_tree:
                raise ValueError("parent_files_do_not_match_their_manifest")
            return out / twin
    raise ValueError("parent_tree_not_found")


def post_check(repository: Path, receipt: dict, seed: bytes, scratch: Path, ledger: tuple | None = None,
               run: Callable[..., dict[str, list[float]]] = measure) -> dict:
    """Is the promoted twin really the judged candidate, and is it, on new tasks, no worse than before?

    A gain is not demanded twice: a real but small one often misses the threshold in a single repeat. An unfinished
    check raises instead of answering, and the agent undoes a promotion that gets no answer in time.
    """
    twin, tree = receipt["twin"], receipt["candidate_tree_sha256"]
    keys = ("twin", "parent_tree_sha256", "candidate_tree_sha256")
    answer = {"schema": "lab-siie-post-check@1", **{key: receipt[key] for key in keys}}
    folder = repository / twin
    listed = {row["path"] for row in json.loads((folder / "MANIFEST.json").read_text(encoding="utf-8"))["files"]}
    found = {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file() or path.is_symlink()}
    if found - {"MANIFEST.json", "README.md"} != listed - {"README.md"} or manifest_tree(folder) != tree:
        return {**answer, "status": "FAILED", "reason": "the twin is not the judged candidate"}
    baseline = before_promotion(repository, twin, receipt["parent_tree_sha256"], scratch)
    result = compare(baseline, folder, FAMILIES[twin], seed, ledger, run)
    if "baseline" in result.get("failed", {}):
        raise RuntimeError(f"baseline_failed:{result['failed']['baseline']}")
    worse = [name for name, row in result.get("components", {}).items() if row["verdict"] == "worse"]
    failed = result["status"] == "REJECTED" or bool(worse)
    reason = "worse than before: " + ", ".join(worse) if worse else result.get("reason") or "not worse than before"
    return {**answer, **result, "status": "FAILED" if failed else "PASSED", "reason": reason,
            "gain_repeated": result["status"] == "IMPROVED"}


def read_ledger(folder: Path) -> tuple[dict, list[dict]]:
    """Open tasks and Reverse's own judged submissions, oldest first."""
    offered = json.loads((folder / "tasks.json").read_text(encoding="utf-8"))["tasks"]
    records = [json.loads(line) for line in (folder / "evidence.jsonl").read_text(encoding="utf-8").splitlines()]
    return offered, [r for r in records if r["project"]["id"] == "aether_reverse"
                     and r["verdict"] in ("accepted", "rejected", "failed") and r["task"]["id"] in offered]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--repository", type=Path, help="agent checkout with history: check its promoted twin again")
    parser.add_argument("--receipt", type=Path, help="pending promotion receipt, with --repository")
    parser.add_argument("--proposal", type=Path, help="omit to compare two trees, such as a parent and its twin")
    parser.add_argument("--family", choices=("genesis", "reverse"), help="needed without --proposal")
    parser.add_argument("--ledger", type=Path, help="lab-ledger folder with Reverse's real history")
    parser.add_argument("--judged", type=Path, help="folder of earlier verdicts, one file per candidate tree")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    seed = os.urandom(32)  # drawn after the candidate was written; published in the verdict, never used again
    try:
        ledger = read_ledger(args.ledger) if args.ledger else None
        if args.repository:
            receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
            probe(args.repository / receipt["twin"])
            with tempfile.TemporaryDirectory() as scratch:
                os.chmod(scratch, 0o755)  # the container reads the old twin as another user
                result = post_check(args.repository, receipt, seed, Path(scratch), ledger)
            args.proposal = None
        elif args.proposal:
            probe(args.candidate)
            result = verdict(args.candidate, args.proposal, args.baseline, seed, ledger, judged=args.judged)
        else:
            probe(args.candidate)
            result = compare(args.baseline, args.candidate, args.family, seed, ledger)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, SyntaxError) as error:
        # a refused second exam is a correct answer, not a broken run; promotion accepts only IMPROVED
        status = "REFUSED" if str(error) == ALREADY_JUDGED else "REJECTED"
        result = {"schema": "lab-siie-behavior-verdict@1", "status": status, "reason": str(error)[:400]}
    result["seed"] = seed.hex()
    result["judged_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.proposal:
        with contextlib.suppress(OSError, ValueError, KeyError, TypeError, SyntaxError):
            (args.out.parent / "static.json").write_text(
                json.dumps(validate(args.candidate, args.proposal), indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, sort_keys=True))
    return 2 if result["status"] == "REJECTED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
