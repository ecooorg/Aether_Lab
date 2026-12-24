"""Runs inside the disposable container: answers one request per line and never sees an outcome in advance.

Protocol (JSON lines): first {"family": ...}; then either {"population": [...]} -> {"chosen": i}, or
{"reset": true} / {"seen": item} (no answer) and {"ask": [target, metric]} -> {"p": x, "fitness": y}.
"""
import json
import sys


def main() -> None:
    sys.dont_write_bytecode = True
    out = sys.stdout
    sys.stdout = sys.stderr  # whatever the measured code prints must not mix into the answers
    family = json.loads(sys.stdin.readline())["family"]
    sys.path.insert(0, "/tree/src" if family == "genesis" else "/tree")
    if len(sys.argv) > 1:  # tests run without a container and pass the tree path
        sys.path.insert(0, sys.argv[1] + ("/src" if family == "genesis" else ""))
    if family == "genesis":
        import hashlib

        from aether_genesis import evolution
    else:
        from aether.core import outcome_predictor as predictor
    history: list = []
    for line in sys.stdin:
        request = json.loads(line)
        try:
            if "reset" in request:
                history = []
                continue
            if "seen" in request:
                history.append(request["seen"])
                continue
            if family == "genesis":
                population = request["population"]
                ids = [hashlib.sha256(f"anchor-{p['i']}".encode()).hexdigest() for p in population]
                records = [
                    evolution.CandidateRecord(
                        ids[k], None, 0, float(p["quality"]), tuple(p["descriptor"]), ids[k], "anchor"
                    )
                    for k, p in enumerate(population)
                ]
                chosen = evolution.ParentSelector().select(records)
                answer = {"chosen": ids.index(chosen.candidate_sha256)}
            else:
                made = predictor.predict(list(history), *request["ask"])
                answer = {"p": float(made["p_validated"]), "fitness": float(made["expected_fitness"])}
        except Exception as error:  # a broken candidate scores as failure
            answer = {"error": f"{type(error).__name__}: {error}"[:200]}
        out.write(json.dumps(answer) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
