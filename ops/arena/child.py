"""Runs one twin on anchor tasks. Started by runner.py with a scrubbed environment (no keys, empty env, isolated mode).

stdin: {"twin_dir": str, "tasks": [...]}; stdout: {"results": [...]}. The child never sees the anchor seed, only tasks.
"""

import json
import sys


def run_genesis(payload: dict) -> int:
    """Parent selection family: the twin ParentSelector picks one candidate per population; hidden values stay here."""
    import hashlib

    sys.path.insert(0, payload["twin_dir"] + "/src")
    from aether_genesis import evolution  # noqa: E402

    results = []
    for task in payload["tasks"]:
        try:
            ids = [hashlib.sha256(f"anchor-{p['i']}".encode()).hexdigest() for p in task["population"]]
            records = [
                evolution.CandidateRecord(
                    ids[k], None, 0, float(p["quality"]), tuple(p["descriptor"]), ids[k], "anchor"
                )
                for k, p in enumerate(task["population"])
            ]
            chosen = evolution.ParentSelector().select(records)
            results.append({"ok": True, "chosen": ids.index(chosen.candidate_sha256)})
        except Exception as error:
            results.append({"ok": False, "error": f"{type(error).__name__}: {error}"[:300]})
    sys.stdout.write(json.dumps({"results": results}))
    return 0


def main() -> int:
    sys.dont_write_bytecode = True
    payload = json.loads(sys.stdin.read())
    if payload.get("family") == "genesis":
        return run_genesis(payload)
    sys.path.insert(0, payload["twin_dir"])
    from aether.core import outcome_predictor as predictor  # noqa: E402

    results = []
    for task in payload["tasks"]:
        try:
            report = predictor.walk_forward(task["history"])
            results.append({"ok": True, "report": report})
        except Exception as error:  # a broken patch scores as failure, it must not stop the round
            results.append({"ok": False, "error": f"{type(error).__name__}: {error}"[:300]})
    sys.stdout.write(json.dumps({"results": results}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
