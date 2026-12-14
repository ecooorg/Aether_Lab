"""Child process: load the candidate under the task policy, run it on the given inputs, optionally time it."""

from __future__ import annotations

import json
import sys

from . import benchmark, tasks


def main() -> int:
    request = json.loads(sys.stdin.read())
    task = tasks.get(request["task"])
    candidate = tasks.load(request["source"], task)
    baseline = tasks.load(task.baseline_source(), task)
    inputs = {name: list(values) for name, values in request["inputs"].items()}
    outputs = {name: candidate(list(values)) for name, values in inputs.items()}
    answer: dict[str, object] = {"status": "ok", "outputs": outputs, "measurement": None}
    if request.get("measure"):
        answer["measurement"] = benchmark.measure(baseline, candidate)
    sys.stdout.write(json.dumps(answer))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
