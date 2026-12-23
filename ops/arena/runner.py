"""Arena runner (phase 0): measures twin patches on the hidden anchor. Lab never writes to the projects.

Modes: ``empty`` (round without patches, end to end), ``round`` (patches from --patches), ``aa`` (noise of the arena,
twin against its own copy on independent task sets), ``control`` (a known-good and a known-bad patch
must be told apart).
Families: ``reverse`` (outcome predictor of Aether_Reverse) and ``genesis`` (parent selection of Aether_Genesis).
Output: one JSON file; the workflow stores it in the private Aether-data repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor  # noqa: E402

CHILD = Path(__file__).resolve().parent / "child.py"
MAX_EDITS, MAX_EDIT_BYTES = 8, 16 * 1024
FAMILY = "reverse"  # "reverse" or "genesis"; set by main() from --family
CONTROLS = {
    "reverse": ("2.0", "1e9", ("0.25", "0.5", "1.0", "2.0", "4.0", "8.0")),
    "genesis": ("0.25", "50.0", ("0.0", "0.1", "0.25", "0.5", "1.0", "2.0")),
}
TWIN_NAMES = {"reverse": "aether_reverse", "genesis": "aether_genesis"}


def make_tasks(seed: bytes, stream: str, round_id: int, count: int) -> list[dict]:
    if FAMILY == "genesis":
        return anchor.genesis_tasks(seed, stream, round_id, count)
    return anchor.reverse_tasks(seed, stream, round_id, count)


def score_genesis(twin_dir: Path, tasks: list[dict]) -> dict:
    """Gain of the twin's parent choice over quality-only selection, measured on the hidden true values."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    public = [{"population": t["population"]} for t in tasks]
    done = subprocess.run(
        [sys.executable, "-I", str(CHILD)],
        input=json.dumps({"twin_dir": str(twin_dir), "family": "genesis", "tasks": public}),
        capture_output=True,
        text=True,
        timeout=300,
        env=env,
        cwd=tempfile.gettempdir(),
    )
    if done.returncode != 0:
        return {"ok": False, "error": done.stderr[-300:]}
    rows = json.loads(done.stdout)["results"]
    gains, failed, solved = [], 0, 0
    for task, row in zip(tasks, rows, strict=True):
        if not row.get("ok"):
            failed += 1
            gains.append(-1.0)
            continue
        pop = task["population"]
        base = max(range(len(pop)), key=lambda k: (pop[k]["quality"], k))
        gain = task["hidden_value"][row["chosen"]] - task["hidden_value"][base]
        gains.append(gain)
        solved += 1 if gain > 0 else 0
    return {
        "ok": True,
        "tasks": len(rows),
        "failed": failed,
        "score": statistics.fmean(gains),
        "solved": solved / max(1, len(rows)),
        "per_task": gains,
    }


def score_twin(twin_dir: Path, tasks: list[dict]) -> dict:
    """Mean Brier gain and MAE gain over the tasks (baseline minus model; higher is better), solved fraction."""
    if FAMILY == "genesis":
        return score_genesis(twin_dir, tasks)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    done = subprocess.run(
        [sys.executable, "-I", str(CHILD)],
        input=json.dumps({"twin_dir": str(twin_dir), "tasks": tasks}),
        capture_output=True,
        text=True,
        timeout=300,
        env=env,
        cwd=tempfile.gettempdir(),
    )
    if done.returncode != 0:
        return {"ok": False, "error": done.stderr[-300:]}
    rows = json.loads(done.stdout)["results"]
    gains, solved, failed = [], 0, 0
    for row in rows:
        rep = row.get("report") if row.get("ok") else None
        if not rep or not rep.get("scored"):
            failed += 1
            gains.append(-1.0)
            continue
        gain = (rep["brier_base"] - rep["brier_model"]) + (rep["fitness_mae_base"] - rep["fitness_mae_model"])
        gains.append(gain)
        solved += (
            1 if rep["brier_model"] < rep["brier_base"] and rep["fitness_mae_model"] < rep["fitness_mae_base"] else 0
        )
    return {
        "ok": True,
        "tasks": len(rows),
        "failed": failed,
        "score": statistics.fmean(gains),
        "solved": solved / max(1, len(rows)),
        "per_task": gains,
    }


def verify_manifest(twin: Path) -> str | None:
    """The twin must match its MANIFEST.json (sha256 of every listed file); returns an error text or None."""
    try:
        manifest = json.loads((twin / "MANIFEST.json").read_text(encoding="utf-8"))
        for row in manifest["files"]:
            if hashlib.sha256((twin / row["path"]).read_bytes()).hexdigest() != row["sha256"]:
                return f"hash_mismatch:{row['path']}"
    except (OSError, ValueError, KeyError) as error:
        return f"manifest_unreadable:{error}"
    return None



def evaluator_provenance() -> dict[str, str]:
    """Return the exact Lab checkout revision and package version used for an evaluation."""
    root = Path(__file__).resolve().parents[2]
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()
    version_source = (root / "polygon" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r"""^__version__\s*=\s*['"]([^'"]+)['"]""", version_source, re.MULTILINE)
    if match is None:
        raise RuntimeError("Lab package version is not declared")
    return {"evaluator_revision": revision, "evaluator_version": match.group(1)}


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(root.rglob("*")):
        relative = item.relative_to(root).as_posix()
        if any(part in {".git", "__pycache__"} for part in item.relative_to(root).parts):
            continue
        if relative == "APPLIED.json":
            continue  # receipt is bound to this digest and must not hash itself
        if item.is_symlink():
            raise ValueError("symlink_in_candidate_tree:" + relative)
        if item.is_file():
            digest.update(relative.encode("utf-8") + b"\\0")
            digest.update(item.read_bytes())
            digest.update(b"\\0")
    return digest.hexdigest()



def score_project_tree(twin: Path, seed: bytes, round_id: int, count: int,
                      stream: str = "postcheck-anchor") -> dict:
    """Score one exact project snapshot with Lab's independent hidden evaluator."""
    twin = twin.resolve()
    problem = verify_manifest(twin)
    if problem:
        return {"status": "rejected", "reason": problem}
    try:
        digest = _tree_digest(twin)
    except (OSError, ValueError) as error:
        return {"status": "rejected", "accepted": False, "reason": str(error)}
    measured = score_twin(twin, make_tasks(seed, stream, round_id, count))
    if measured.get("ok") is not True:
        return {
            "status": "rejected",
            "reason": measured.get("error", "evaluation_failed"),
            "measurement": measured,
        }
    return {
        "status": "scored", "tree_sha256": digest,
        "score": measured["score"], "solved": measured.get("solved"),
        "failed": measured.get("failed", 0), "stream": stream,
    }


def postcheck_project(baseline_twin: Path, candidate_twin: Path, seed: bytes,
                      round_id: int, count: int, noise: float | None) -> dict:
    """Fresh independent Lab post-check bound to exact baseline/candidate tree digests."""
    baseline_twin, candidate_twin = baseline_twin.resolve(), candidate_twin.resolve()
    if not baseline_twin.is_dir() or not candidate_twin.is_dir():
        return {"status": "rejected", "accepted": False, "reason": "baseline_or_candidate_missing"}
    for label, root in (("baseline", baseline_twin), ("candidate", candidate_twin)):
        problem = verify_manifest(root)
        if problem:
            return {"status": "rejected", "accepted": False, "reason": label + ":" + problem}
    if noise is None or not math.isfinite(float(noise)) or float(noise) < 0:
        return {"status": "rejected", "accepted": False, "reason": "aa_noise_calibration_missing"}
    try:
        baseline_digest = _tree_digest(baseline_twin)
        candidate_digest = _tree_digest(candidate_twin)
    except (OSError, ValueError) as error:
        return {"status": "rejected", "reason": str(error)}
    if baseline_digest == candidate_digest:
        return {"status": "rejected", "accepted": False, "reason": "candidate_tree_unchanged"}
    results = {}
    threshold = 2.0 * float(noise)
    for stream in ("postcheck-anchor", "postcheck-fresh"):
        tasks = make_tasks(seed, stream, round_id, count)
        base = score_twin(baseline_twin, tasks)
        candidate = score_twin(candidate_twin, tasks)
        if not (base.get("ok") and candidate.get("ok")):
            return {"status": "rejected", "accepted": False,
                    "reason": stream + "_evaluation_failed",
                    "baseline": base, "candidate": candidate}
        gain = candidate["score"] - base["score"]
        if candidate.get("failed", 1) != 0:
            return {"status": "rejected", "accepted": False,
                    "reason": stream + "_candidate_failures",
                    "baseline": base, "candidate": candidate}
        results[stream] = {"baseline_score": base["score"], "candidate_score": candidate["score"],
                           "gain": gain, "threshold": threshold}
    accepted = all(row["gain"] > threshold for row in results.values())
    return {
        "schema": "lab-postcheck@1", "status": "verified" if accepted else "rejected",
        "accepted": accepted, "family": FAMILY, "round_id": round_id,
        "baseline_tree_sha256": baseline_digest, "candidate_tree_sha256": candidate_digest,
        "noise": float(noise), "threshold": threshold, "streams": results,
        **evaluator_provenance(),
    }


def rollback_tree(baseline_twin: Path, candidate_twin: Path) -> dict:
    """Restore the exact baseline tree and verify its digest after rollback."""
    baseline_twin, candidate_twin = baseline_twin.resolve(), candidate_twin.resolve()
    try:
        expected = _tree_digest(baseline_twin)
        if candidate_twin.exists():
            shutil.rmtree(candidate_twin)
        shutil.copytree(baseline_twin, candidate_twin)
        restored = _tree_digest(candidate_twin)
    except (OSError, ValueError) as error:
        return {"rollback_performed": False, "reason": type(error).__name__}
    return {
        "rollback_performed": restored == expected,
        "expected_tree_sha256": expected,
        "restored_tree_sha256": restored,
    }


def apply_patch(twin_src: Path, patch: dict, dest: Path) -> str | None:
    """Copy the twin and apply string edits. Returns an error text or None."""
    if patch.get("schema") != "arena-patch@1" or patch.get("twin") != TWIN_NAMES[FAMILY]:
        return "bad_schema_or_twin"
    edits = patch.get("edits")
    if not isinstance(edits, list) or not 0 < len(edits) <= MAX_EDITS:
        return "bad_edit_count"
    manifest = json.loads((twin_src / "MANIFEST.json").read_text(encoding="utf-8"))
    allowed = {row["path"] for row in manifest["files"]}
    shutil.copytree(twin_src, dest, ignore=shutil.ignore_patterns("__pycache__"))
    for edit in edits:
        path = edit.get("path")
        if path not in allowed:
            return f"path_not_in_twin:{path}"
        if len(edit.get("find", "")) > MAX_EDIT_BYTES or len(edit.get("replace", "")) > MAX_EDIT_BYTES:
            return "edit_too_large"
        text = (dest / path).read_text(encoding="utf-8")
        if text.count(edit.get("find", "\0")) != 1:
            return f"find_not_unique:{path}"
        (dest / path).write_text(text.replace(edit["find"], edit["replace"]), encoding="utf-8")
    return None


def evaluate_patch(
    twin_src: Path, patch: dict, seed: bytes, round_id: int, count: int, base_hidden: dict, base_fresh: dict
):
    """Gain on this round's anchor tasks and on a fresh set the author never saw; both must exceed the threshold."""
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "twin"
        problem = apply_patch(twin_src, patch, dest)
        if problem:
            return {"status": "rejected", "reason": problem}
        hidden = score_twin(dest, make_tasks(seed, "round", round_id, count))
        fresh = score_twin(dest, make_tasks(seed, "fresh", round_id, count))
    if not (hidden["ok"] and fresh["ok"]):
        return {"status": "rejected", "reason": "run_failed"}
    return {
        "status": "measured",
        "gain_round": hidden["score"] - base_hidden["score"],
        "gain_fresh": fresh["score"] - base_fresh["score"],
        "failed_tasks": hidden["failed"] + fresh["failed"],
    }


def decide(result: dict, noise: float | None) -> dict:
    if result.get("status") != "measured":
        return result
    if noise is None:
        result["accepted"], result["note"] = False, "no_aa_noise_calibration"
        return result
    threshold = 2.0 * noise
    result["threshold"] = threshold
    result["accepted"] = (
        result["gain_round"] > threshold and result["gain_fresh"] > threshold and result["failed_tasks"] == 0
    )
    return result


def aa_noise(twin_src: Path, seed: bytes, rounds: int, count: int) -> dict:
    """Twin against its own copy: same code on independent task sets; sigma per set is std(diff) / sqrt(2)."""
    diffs = []
    for r in range(rounds):
        a = score_twin(twin_src, make_tasks(seed, "aa-a", r, count))
        b = score_twin(twin_src, make_tasks(seed, "aa-b", r, count))
        diffs.append(a["score"] - b["score"])
    sigma = statistics.pstdev(diffs) / math.sqrt(2) if len(diffs) > 1 else 0.0
    return {"rounds": rounds, "tasks_per_set": count, "noise": sigma, "mean_diff": statistics.fmean(diffs)}


def _prior_patch(old: str, new: str) -> dict:
    if FAMILY == "genesis":
        head = "def __init__(self, novelty_weight: float = "
        return {
            "schema": "arena-patch@1",
            "twin": TWIN_NAMES[FAMILY],
            "edits": [
                {
                    "path": "src/aether_genesis/parent_selection.py",
                    "find": f"{head}{old}, neighbors: int = 5)",
                    "replace": f"{head}{new}, neighbors: int = 5)",
                }
            ],
        }
    return {
        "schema": "arena-patch@1",
        "twin": TWIN_NAMES[FAMILY],
        "edits": [
            {
                "path": "aether/core/outcome_predictor.py",
                "find": f"PRIOR_STRENGTH = {old}",
                "replace": f"PRIOR_STRENGTH = {new}",
            }
        ],
    }


def run_controls(
    twin_src: Path, seed: bytes, round_id: int, count: int, sigma: float, base_hidden: dict, base_fresh: dict
) -> dict:
    """Negative control: the tuned parameter is pushed to a harmful value (must lose clearly). Positive control: a known
    improvement, made by weakening the twin first and then restoring it with a patch (must win clearly). Also reports a
    patch tuned on the public dev seed."""
    GOOD, BAD, GRID = CONTROLS[FAMILY]
    out = {
        "negative": evaluate_patch(twin_src, _prior_patch(GOOD, BAD), seed, round_id, count, base_hidden, base_fresh)
    }
    with tempfile.TemporaryDirectory() as tmp:
        weak = Path(tmp) / "weak"
        apply_patch(twin_src, _prior_patch(GOOD, BAD), weak)
        weak_hidden = score_twin(weak, make_tasks(seed, "round", round_id, count))
        weak_fresh = score_twin(weak, make_tasks(seed, "fresh", round_id, count))
        out["positive"] = evaluate_patch(weak, _prior_patch(BAD, GOOD), seed, round_id, count, weak_hidden, weak_fresh)
    dev_tasks = make_tasks(anchor.DEV_SEED, "dev", 0, count)
    best, best_score = GOOD, -1e9
    for value in GRID:
        with tempfile.TemporaryDirectory() as tmp:
            if apply_patch(twin_src, _prior_patch(GOOD, value), Path(tmp) / "t"):
                continue
            score = score_twin(Path(tmp) / "t", dev_tasks)["score"]
        if score > best_score:
            best, best_score = value, score
    out["tuned_on_dev"] = evaluate_patch(
        twin_src, _prior_patch(GOOD, best), seed, round_id, count, base_hidden, base_fresh
    )
    out["tuned_on_dev"]["tuned_value"] = best
    for res in out.values():
        res["ratio_to_noise"] = res["gain_round"] / sigma if res.get("status") == "measured" and sigma else None
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--mode", choices=["empty", "round", "aa", "control", "postcheck", "score"], required=True)
    p.add_argument("--twin", type=Path, required=True, help="directory holding the twin (MANIFEST.json + files)")
    p.add_argument(
        "--baseline-twin", type=Path,
        help="pre-apply twin snapshot for independent post-check",
    )
    p.add_argument("--rollback-on-failure", action="store_true")
    p.add_argument(
        "--stream",
        default="postcheck-anchor",
        choices=["postcheck-anchor", "postcheck-fresh", "round", "fresh"],
    )
    p.add_argument("--patches", type=Path, help="directory of arena-patch@1 json files")
    p.add_argument("--config", type=Path, default=Path("config/arena.json"))
    p.add_argument("--round-id", type=int, default=0)
    p.add_argument("--tasks", type=int, default=12)
    p.add_argument("--rounds", type=int, default=8)
    p.add_argument("--family", choices=["reverse", "genesis"], default="reverse")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--dev-seed", action="store_true", help="tests only: use the public dev seed")
    a = p.parse_args(argv)
    global FAMILY
    FAMILY = a.family
    a.twin = a.twin.resolve()
    if a.mode != "postcheck":
        problem = verify_manifest(a.twin)
        if problem:
            print(f"twin rejected: {problem}", file=sys.stderr)
            return 3
    secret = os.environ.get("ECOOORG_DATA_TOKEN", "")
    if not a.dev_seed and not secret:
        print("ECOOORG_DATA_TOKEN is not set", file=sys.stderr)
        return 2
    seed = anchor.DEV_SEED if a.dev_seed else anchor.derive_seed(secret)
    config = json.loads(a.config.read_text(encoding="utf-8")) if a.config.exists() else {}
    noise = (config.get("acceptance") or {}).get("aa_noise" if a.family == "reverse" else "aa_noise_genesis")
    out: dict = {
        "schema": "arena-result@1",
        "mode": a.mode,
        "family": a.family,
        "anchor": anchor.ANCHOR_VERSION,
        "round_id": a.round_id,
        "tasks_per_set": a.tasks,
        **evaluator_provenance(),
        "calls": 0,
        "note": "phase 0 measures the model-free part only, so budget unit = task and calls = 0",
    }
    if a.mode == "postcheck":
        if a.baseline_twin is None:
            print("--baseline-twin is required for postcheck", file=sys.stderr)
            return 2
        try:
            out = postcheck_project(
                a.baseline_twin, a.twin, seed, a.round_id, a.tasks, noise
            )
        except Exception as error:
            out = {
                "schema": "lab-postcheck@1",
                "status": "rejected",
                "accepted": False,
                "reason": "postcheck_exception:" + type(error).__name__,
            }
        if out.get("accepted") is not True and a.rollback_on_failure:
            out.update(rollback_tree(a.baseline_twin, a.twin))
        out["mode"] = "postcheck"
        out["family"] = a.family
    elif a.mode == "score":
        out = score_project_tree(a.twin, seed, a.round_id, a.tasks, a.stream)
        out["mode"] = "score"
        out["family"] = a.family
    elif a.mode == "aa":
        out["aa"] = aa_noise(a.twin, seed, a.rounds, a.tasks)
    else:
        base_hidden = score_twin(
            a.twin, make_tasks(seed, "round", a.round_id, a.tasks)
        )
        base_fresh = score_twin(
            a.twin, make_tasks(seed, "fresh", a.round_id, a.tasks)
        )
        out["baseline"] = {
            "round": {k: v for k, v in base_hidden.items() if k != "per_task"},
            "fresh": {k: v for k, v in base_fresh.items() if k != "per_task"},
        }
        if a.mode == "control":
            sigma = (
                noise if noise is not None
                else aa_noise(a.twin, seed, a.rounds, a.tasks)["noise"]
            )
            out["noise"] = sigma
            out["control"] = run_controls(
                a.twin, seed, a.round_id, a.tasks, sigma, base_hidden, base_fresh
            )
            pos, neg = out["control"]["positive"], out["control"]["negative"]
            out["gate_passed"] = bool(
                pos.get("status") == "measured"
                and neg.get("status") == "measured"
                and sigma
                and pos["gain_round"] > 2 * sigma
                and neg["gain_round"] < -2 * sigma
            )
        elif a.mode == "round":
            out["patches"] = {}
            for patch_path in sorted((a.patches or Path("/nonexistent")).glob("*.json")):
                try:
                    patch = json.loads(patch_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    out["patches"][patch_path.name] = {
                        "status": "rejected", "reason": "bad_json"
                    }
                    continue
                measured = evaluate_patch(
                    a.twin, patch, seed, a.round_id, a.tasks, base_hidden, base_fresh
                )
                out["patches"][patch_path.name] = decide(measured, noise)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k in ("mode", "family", "aa", "gate_passed", "noise")}))
    if a.mode == "postcheck" and out.get("accepted") is not True:
        return 4
    if a.mode == "score" and out.get("status") != "scored":
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
