"""Runs inside the disposable container: answers one request per line and never sees an outcome in advance.

First line {"family": "genesis" | "reverse"}. Then, for genesis: {"solve": task} -> {"sources": [...]} and
{"population": [...]} -> {"chosen": i}. For reverse: {"reset": true} / {"seen": item} (no answer),
{"ask": [target, metric]} -> {"p", "fitness"}, {"world": tasks} (no answer), {"choose": records, "seed": n} ->
{"task": id}, {"record": r} (no answer) and {"forecast": id} -> {"p": x}.

Entry points a twin must keep: Genesis scripts/lab_submit.solve, evolution.ParentSelector; Reverse
scripts/lab_submit.choose_task and forecast, aether.core.outcome_predictor.predict.
"""
import hashlib
import importlib.util
import json
import random
import sys


def script(tree: str):
    spec = importlib.util.spec_from_file_location("twin_lab_submit", f"{tree}/scripts/lab_submit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Genesis:
    def __init__(self, tree: str):
        sys.path.insert(0, f"{tree}/src")
        self.tree, self.submit = tree, None

    def solve(self, request: dict) -> dict:
        self.submit = self.submit or script(self.tree)
        return {"sources": [str(s) for s in self.submit.solve(request["solve"])[:3]]}

    def population(self, request: dict) -> dict:
        from aether_genesis import evolution

        rows = request["population"]
        ids = [hashlib.sha256(f"anchor-{p['i']}".encode()).hexdigest() for p in rows]
        records = [
            evolution.CandidateRecord(i, None, 0, float(p["quality"]), tuple(p["descriptor"]), i, "anchor")
            for i, p in zip(ids, rows, strict=True)
        ]
        return {"chosen": ids.index(evolution.ParentSelector().select(records).candidate_sha256)}


class Reverse:
    def __init__(self, tree: str):
        sys.path.insert(0, tree)
        self.tree, self.submit = tree, None
        self.history: list = []
        self.tasks: dict = {}
        self.records: list = []

    def reset(self, _request: dict) -> None:
        self.history = []

    def seen(self, request: dict) -> None:
        self.history.append(request["seen"])

    def ask(self, request: dict) -> dict:
        from aether.core import outcome_predictor

        made = outcome_predictor.predict(list(self.history), *request["ask"])
        return {"p": float(made["p_validated"]), "fitness": float(made["expected_fitness"])}

    def world(self, request: dict) -> None:
        self.submit = self.submit or script(self.tree)
        self.tasks, self.records = request["world"], []

    def choose(self, request: dict) -> dict:
        return {"task": self.submit.choose_task(self.tasks, request["choose"], random.Random(request["seed"]))}

    def record(self, request: dict) -> None:
        self.records.append(request["record"])

    def forecast(self, request: dict) -> dict:
        return {"p": float(self.submit.forecast(list(self.records), request["forecast"], self.tasks))}


SILENT = {"reset", "seen", "world", "record"}


def main() -> None:
    sys.dont_write_bytecode = True
    out = sys.stdout
    sys.stdout = sys.stderr  # whatever the measured code prints must not mix into the answers
    tree = sys.argv[1] if len(sys.argv) > 1 else "/tree"  # tests run without a container and pass the path
    agent = {"genesis": Genesis, "reverse": Reverse}[json.loads(sys.stdin.readline())["family"]](tree)
    for line in sys.stdin:
        request = json.loads(line)
        name = next(iter(request))
        try:
            made = getattr(agent, name)(request)
        except Exception as error:  # a broken candidate scores as failure
            made = {"error": f"{type(error).__name__}: {error}"[:200]}
        if name in SILENT and not made:
            continue
        out.write(json.dumps(made) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
