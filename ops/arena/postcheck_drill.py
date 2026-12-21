"""Exercise Lab's exact-tree post-check and rollback on isolated copies of both real twins."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import runner


def refresh_manifest(root: Path) -> None:
    manifest_path = root / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = []
    for row in manifest["files"]:
        target = root / row["path"]
        if target.is_symlink() or not target.is_file():
            raise ValueError("unsafe manifest entry: " + row["path"])
        data = target.read_bytes()
        rows.append({
            **row,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    manifest["files"] = rows
    manifest["total_bytes"] = sum(row["bytes"] for row in rows)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def load_apply_engine(family: str, repository: Path):
    if family == "reverse":
        sys.path.insert(0, str(repository))
        source = repository / "scripts" / "twin_apply.py"
        module_name = "reverse_twin_apply"
    else:
        sys.path.insert(0, str(repository / "scripts"))
        source = repository / "scripts" / "twin_apply.py"
        module_name = "genesis_twin_apply"
    spec = importlib.util.spec_from_file_location(module_name, source)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {family} twin apply engine")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _copy_twin(source: Path, destination: Path) -> None:
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__"))


def exercise_family(
    family: str,
    twin: Path,
    repository: Path,
    seed: bytes,
    round_id: int,
    count: int,
    noise: float,
) -> dict:
    runner.FAMILY = family
    problem = runner.verify_manifest(twin)
    if problem:
        raise ValueError(f"{family} source twin is invalid: {problem}")
    apply_engine = load_apply_engine(family, repository)
    good, bad, _ = runner.CONTROLS[family]
    twin_name = runner.TWIN_NAMES[family]
    with tempfile.TemporaryDirectory(prefix=f"lab-postcheck-{family}-") as tmp:
        weak = Path(tmp) / "weak"
        restored = Path(tmp) / "restored"
        bad_candidate = Path(tmp) / "bad"
        _copy_twin(twin, weak)
        negative_apply = apply_engine.apply_edits(
            weak, runner._prior_patch(good, bad), twin_name
        )
        if negative_apply is not None:
            raise RuntimeError(
                f"{family} agent apply engine rejected negative control: {negative_apply}"
            )
        _copy_twin(weak, restored)
        positive_apply = apply_engine.apply_edits(
            restored, runner._prior_patch(bad, good), twin_name
        )
        if positive_apply is not None:
            raise RuntimeError(
                f"{family} agent apply engine rejected positive control: {positive_apply}"
            )
        positive = runner.postcheck_project(
            weak, restored, seed, round_id, count, noise
        )

        _copy_twin(twin, bad_candidate)
        negative_apply_again = apply_engine.apply_edits(
            bad_candidate, runner._prior_patch(good, bad), twin_name
        )
        if negative_apply_again is not None:
            raise RuntimeError(
                f"{family} agent apply engine rejected rollback control: {negative_apply_again}"
            )
        negative = runner.postcheck_project(
            twin, bad_candidate, seed, round_id, count, noise
        )
        if positive.get("accepted") is not True:
            raise AssertionError(f"{family} positive control failed Lab post-check")
        if negative.get("accepted") is not False:
            raise AssertionError(f"{family} negative control unexpectedly passed")

        rollback = runner.rollback_tree(twin, bad_candidate)
        if rollback.get("rollback_performed") is not True:
            raise AssertionError(f"{family} exact-tree rollback failed")
        return {
            "family": family,
            "agent_apply": {
                "negative_control": "applied",
                "positive_control": "applied",
                "rollback_control": "applied",
            },
            "positive_postcheck": positive,
            "negative_postcheck": negative,
            "rollback": rollback,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reverse-twin", type=Path, required=True)
    parser.add_argument("--genesis-twin", type=Path, required=True)
    parser.add_argument("--reverse-repo", type=Path, required=True)
    parser.add_argument("--genesis-repo", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("config/arena.json"))
    parser.add_argument("--round-id", type=int, default=0)
    parser.add_argument("--tasks", type=int, default=12)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    token = os.environ.get("ECOOORG_DATA_TOKEN", "")
    if not token:
        print("ECOOORG_DATA_TOKEN missing; post-check drill fails closed")
        return 2
    config = json.loads(args.config.read_text(encoding="utf-8"))
    acceptance = config.get("acceptance", {})
    seed = runner.anchor.derive_seed(token)
    results = {}
    for family, twin, repository, key in (
        ("reverse", args.reverse_twin, args.reverse_repo, "aa_noise"),
        ("genesis", args.genesis_twin, args.genesis_repo, "aa_noise_genesis"),
    ):
        noise = acceptance.get(key)
        if not isinstance(noise, (int, float)) or noise < 0:
            print(f"{family} A/A noise calibration missing; failing closed")
            return 3
        results[family] = exercise_family(
            family,
            twin.resolve(),
            repository.resolve(),
            seed,
            args.round_id,
            args.tasks,
            float(noise),
        )
    receipt = {
        "schema": "lab-bidirectional-postcheck-drill@1",
        "status": "verified",
        "round_id": args.round_id,
        "results": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": "verified", "families": sorted(results)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
