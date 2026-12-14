"""Timing server process (0.7.0). One role per process: ``baseline`` loads only the task's lab-owned baseline and
never sees candidate text; ``candidate`` loads only the candidate. The parent times each request from outside, so a
candidate process can only make itself look slower, never the baseline.

Protocol, one JSON object per line: first {"task", "source"?} -> {"ready": true}; then {"set": NAME, "repeat": N}
runs the function N times on that benchmark input set -> {"ok": true}; {"set": null} is a no-op used to measure the
round-trip overhead.
"""

from __future__ import annotations

import json
import sys

from . import benchmark, tasks


def main() -> int:
    role = sys.argv[1] if len(sys.argv) > 1 else ""
    first = json.loads(sys.stdin.readline())
    task = tasks.get(first["task"])
    if role == "baseline":
        function = tasks.load(task.baseline_source(), task)
    elif role == "candidate":
        function = tasks.load(first["source"], task)
    else:
        return 2
    sets = benchmark.input_sets()
    sys.stdout.write('{"ready": true}\n')
    sys.stdout.flush()
    for line in sys.stdin:
        request = json.loads(line)
        name = request.get("set")
        if name is not None:
            values = sets[name]
            for _ in range(max(1, min(int(request.get("repeat", 1)), 10_000))):
                function(list(values))
        sys.stdout.write('{"ok": true}\n')
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
