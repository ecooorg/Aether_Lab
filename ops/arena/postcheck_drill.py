"""Exercise Lab's exact-tree post-check and rollback on isolated copies of both real twins."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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
        json.dumps(manifest, indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )


def exercise_family(
    family: str,
    twin: Path,
    seed: bytes,
    round_id: int,
    count: int,
    noise: float,
) -> dict:
    runner.FAMILY = family
    problem = runner.verify_manifest(twin)
    if problem:
        raise ValueError(f"{family} source twin is invalid: {problem}")
    good, bad, _ = runner.CONTROLS[family]
    with tempfile.TemporaryDirectory(prefix=f"lab-postcheck-{family}-") as tmp:
        base = Path(tmp) / "baseline"
        weak = Path(tmp) / "weak"
        restored = Path(tmp) / "restored"
        if runner.apply_patch(twin, runner._prior_patch(good, bad), weak):
            raise RuntimeError(f"{family} negative-control patch could not be applied")
        refresh_manifest(weak)
        if runner.apply_patch(weak, runner._prior_patch(bad, good), restored):
            raise RuntimeError(f"{family} positive-control patch could not be applied")
        refresh_manifest(restored)

        positive = runner.postcheck_project(
            weak, restored, seed, round_id, count, noise
        )
        negative = runner.postcheck_project(
            twin, weak, seed, round_id, count, noise
        )
        if positive.get("accepted") is not True:
            raise AssertionError(f"{family} positive control failed Lab post-check")
        if negative.get("accepted") is not False:
            raise AssertionError(f"{family} negative control unexpectedly passed")

        rollback = runner.rollback_tree(twin, weak)
        if rollback.get("rollback_performed") is not True:
            raise AssertionError(f"{family} exact-tree rollback failed")
        return {
            "family": family,
            "positive_postcheck": positive,
            "negative_postcheck": negative,
            "rollback": rollback,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reverse-twin", type=Path, required=True)
    parser.add_argument("--genesis-twin", type=Path, required=True)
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
    for family, twin, key in (
        ("reverse", args.reverse_twin, "aa_noise"),
        ("genesis", args.genesis_twin, "aa_noise_genesis"),
    ):
        noise = acceptance.get(key)
        if not isinstance(noise, (int, float)) or noise < 0:
            print(f"{family} A/A noise calibration missing; failing closed")
            return 3
        results[family] = exercise_family(
            family, twin.resolve(), seed, args.round_id, args.tasks, float(noise)
        )
    receipt = {
        "schema": "lab-bidirectional-postcheck-drill@1",
        "status": "verified",
        "round_id": args.round_id,
        "results": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": "verified", "families": sorted(results)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
