"""Ask for the post-check of a promoted twin: finds pending receipts and starts one exam run for the oldest.

Runs no candidate code; the check itself runs only in ``siie-behavior-evaluate.yml``.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

RUNS = "repos/ecooorg/Aether_Lab/actions"
EXAM = f"{RUNS}/workflows/siie-behavior-evaluate.yml"


def pending(checkouts: Path) -> list[tuple[str, dict]]:
    """(executor, receipt) of every promotion without an outcome, oldest first."""
    found = []
    for executor in ("genesis", "reverse"):
        for path in (checkouts / executor / "twin_generations").glob("*/promotions/*.json"):
            receipt = json.loads(path.read_text(encoding="utf-8"))
            if receipt.get("post_check") == "pending":
                found.append((executor, receipt))
    return sorted(found, key=lambda item: item[1]["promoted_at"])


def answered(receipt: dict, artifacts: list[dict]) -> bool:
    return any(a["created_at"].replace("Z", "+00:00") >= receipt["promoted_at"] for a in artifacts)


def gh(*args: str) -> dict:
    done = subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True)
    return json.loads(done.stdout) if done.stdout.strip() else {}


def main() -> int:
    waiting = pending(Path(sys.argv[1]))
    if waiting and any(gh(f"{EXAM}/runs?status={s}&per_page=1")["total_count"] for s in ("queued", "in_progress")):
        print("an exam is running; the post-check is started later")
        return 0
    for executor, receipt in waiting:
        tree = receipt["candidate_tree_sha256"][:16]
        if answered(receipt, gh(f"{RUNS}/artifacts?name=siie-post-check-{tree}")["artifacts"]):
            continue
        gh("-X", "POST", f"{EXAM}/dispatches", "-f", "ref=main", "-f", f"inputs[executor]={executor}",
           "-f", f"inputs[post_check]={tree}")
        print(f"post-check started: {executor} {receipt['twin']} {tree}")
        return 0
    print("no promotion waits for a post-check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
