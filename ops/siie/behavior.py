"""Behavior verdict for a twin candidate, and the twin-against-parent comparison.

Owner decision 2026-12-24: candidate code may be executed for this evaluation only, inside a disposable
container without network, secrets or write access. All scoring happens here, outside the container.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import threading
import uuid
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "arena")]
import anchor  # noqa: E402
from evaluate_candidate import tree_digest, validate  # noqa: E402

IMAGE = os.environ.get("BEHAVIOR_IMAGE", "python:3.12-slim")
STREAMS = ("postcheck-anchor", "postcheck-fresh")
FAMILIES = {"twin_genesis": "genesis", "twin_revers": "reverse"}
TASKS = {"genesis": 24, "reverse": 160}
NOISE_KEY = {"genesis": "aa_noise_genesis", "reverse": "aa_noise"}
TIMEOUT_SECONDS = 600
MAX_LINE = 4096


def container(tree: Path, script: Path, name: str) -> list[str]:
    return [
        "docker", "run", "--rm", "-i", "--name", name, "--network", "none", "--read-only",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "65534:65534",
        "--pids-limit", "64", "--memory", "768m", "--memory-swap", "768m", "--cpus", "1",
        "--ipc", "none", "--log-driver", "none",
        "-v", f"{tree.resolve()}:/tree:ro", "-v", f"{script.resolve()}:/run.py:ro",
        IMAGE, "python", "-I", "-B", "/run.py",
    ]


def probe(tree: Path) -> None:
    command = container(tree, HERE / "behavior_probe.py", f"probe-{uuid.uuid4().hex}")
    done = subprocess.run(command, check=False, capture_output=True, text=True, timeout=300)
    if done.returncode != 0 or done.stdout.strip() != "isolated":
        raise RuntimeError(f"isolation_probe_failed:{done.stdout.strip()[:300]}{done.stderr[-300:]}")


def _score(ask: Callable[[dict], None], answer: Callable[[], dict], family: str, task: dict) -> float:
    """Gain over the fixed baseline on one task; raises on any broken or missing answer."""
    if family == "genesis":
        population = task["population"]
        ask({"population": population})
        chosen = answer()["chosen"]
        if type(chosen) is not int or not 0 <= chosen < len(population):
            raise ValueError("choice_out_of_range")
        base = max(range(len(population)), key=lambda k: (population[k]["quality"], k))
        return task["hidden_value"][chosen] - task["hidden_value"][base]
    ask({"reset": True})
    model_brier = base_brier = model_mae = base_mae = 0.0
    before: list[dict] = []
    for item in task["history"]:
        if before:
            features = item["features"]
            ask({"ask": [features["target"], features["metric_id"]]})
            made = answer()
            p, fit = float(made["p"]), float(made["fitness"])
            if not (math.isfinite(p) and math.isfinite(fit) and 0 <= p <= 1 and 0 <= fit <= 1):
                raise ValueError("prediction_out_of_range")
            actual = 1.0 if item["status"] == "test_validated" else 0.0
            rate = (sum(row["status"] == "test_validated" for row in before) + 1.0) / (len(before) + 2.0)
            mean = sum(float(row["features"]["fitness"]) for row in before) / len(before)
            model_brier += (p - actual) ** 2
            base_brier += (rate - actual) ** 2
            model_mae += abs(fit - float(features["fitness"]))
            base_mae += abs(mean - float(features["fitness"]))
        ask({"seen": item})
        before.append(item)
    count = len(before) - 1
    return (base_brier - model_brier + base_mae - model_mae) / count


def score(command: list[str], family: str, tasks: list[dict], kill: list[str] | None = None) -> dict:
    """Mean gain over the tasks for the tree served by `command`."""
    process = subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
    )

    def stop() -> None:
        if kill:
            subprocess.run(kill, check=False, capture_output=True)
        process.kill()

    def ask(message: dict) -> None:
        process.stdin.write(json.dumps(message) + "\n")

    def answer() -> dict:
        process.stdin.flush()
        line = process.stdout.readline(MAX_LINE)
        if not line.endswith("\n"):
            raise RuntimeError("no_answer")
        made = json.loads(line)
        if "error" in made:
            raise ValueError(str(made["error"])[:200])
        return made

    timer = threading.Timer(TIMEOUT_SECONDS, stop)
    timer.start()
    gains: list[float] = []
    try:
        ask({"family": family})
        for task in tasks:
            gains.append(_score(ask, answer, family, task))
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
        return {"ok": False, "error": f"{type(error).__name__}: {error}"[:300]}
    finally:
        timer.cancel()
        stop()
        process.wait()
        for stream_ in (process.stdin, process.stdout):
            with contextlib.suppress(OSError):
                stream_.close()
    return {"ok": True, "score": statistics.fmean(gains), "tasks": len(gains)}


def measure(tree: Path, family: str, seed: bytes, stream: str) -> dict:
    make = anchor.genesis_tasks if family == "genesis" else anchor.reverse_tasks
    name = f"behavior-{uuid.uuid4().hex}"
    return score(
        container(tree, HERE / "behavior_child.py", name), family,
        make(seed, stream, 0, TASKS[family]), ["docker", "kill", name],
    )


def compare(
    baseline: Path, candidate: Path, family: str, seed: bytes, noise: float,
    run: Callable[[Path, str, bytes, str], dict] = measure,
) -> dict:
    """IMPROVED only if the gain clears twice the A/A noise on both task sets."""
    threshold = 2.0 * noise
    streams = {}
    for stream in STREAMS:
        base, new = run(baseline, family, seed, stream), run(candidate, family, seed, stream)
        if not (base["ok"] and new["ok"]):
            return {"status": "REJECTED", "reason": "evaluation_failed", "baseline": base, "candidate": new}
        streams[stream] = {"baseline": base["score"], "candidate": new["score"], "gain": new["score"] - base["score"]}
    better = all(row["gain"] > threshold for row in streams.values())
    return {
        "status": "IMPROVED" if better else "NOT_IMPROVED",
        "family": family, "threshold": threshold, "anchor": anchor.ANCHOR_VERSION, "streams": streams,
    }


def manifest_tree(twin: Path) -> str:
    """Tree digest of the files a twin manifest lists, as candidates bind to it."""
    manifest = json.loads((twin / "MANIFEST.json").read_text(encoding="utf-8"))
    return tree_digest({
        row["path"]: hashlib.sha256((twin / row["path"]).read_bytes()).hexdigest() for row in manifest["files"]
    })


def verdict(candidate: Path, proposal: Path, baseline: Path, seed: bytes, noise: float,
            run: Callable[[Path, str, bytes, str], dict] = measure) -> dict:
    static = validate(candidate, proposal)  # nothing runs unless the static checks pass
    if manifest_tree(baseline) != static["parent_tree_sha256"]:
        raise ValueError("baseline_is_not_the_candidate_parent")
    result = compare(baseline, candidate, FAMILIES[static["twin"]], seed, noise, run)
    keys = ("twin", "task_id", "package_id", "parent_tree_sha256", "candidate_tree_sha256")
    return {"schema": "lab-siie-behavior-verdict@1", **{key: static[key] for key in keys}, **result}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--proposal", type=Path, help="omit to compare two trees, such as a parent and its twin")
    parser.add_argument("--family", choices=("genesis", "reverse"), help="needed without --proposal")
    parser.add_argument("--config", type=Path, default=HERE.parents[1] / "config/arena.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    seed = anchor.derive_seed(os.environ["ECOOORG_DATA_TOKEN"])
    noise = json.loads(args.config.read_text(encoding="utf-8"))["acceptance"]
    try:
        probe(args.candidate)
        if args.proposal:
            family = FAMILIES[json.loads(args.proposal.read_text(encoding="utf-8"))["twin"]]
            result = verdict(args.candidate, args.proposal, args.baseline, seed, noise[NOISE_KEY[family]])
        else:
            result = compare(args.baseline, args.candidate, args.family, seed, noise[NOISE_KEY[args.family]])
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, SyntaxError) as error:
        result = {"schema": "lab-siie-behavior-verdict@1", "status": "REJECTED", "reason": str(error)[:400]}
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
