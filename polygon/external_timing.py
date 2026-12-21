"""Benchmark with parent-side timing (0.7.0), replacing self-reported timing by the candidate process.

Two persistent processes: a trusted one that runs only the lab baseline (it times both the baseline and the control)
and a candidate one. Each round the parent times, from outside, one request per role in a rotating order, subtracts
the measured round-trip overhead and divides by the repeat count. The result has the same shape as
``benchmark.measure`` so the acceptance rule is unchanged.
"""

from __future__ import annotations

import json
import math
import select
import statistics
import subprocess
import sys
import time
from typing import IO, Any

from . import benchmark, isolation

TARGET_SECONDS = 0.005  # each timed request runs the function long enough to dwarf the pipe overhead
OVERHEAD_PROBES = 15


class TimingError(RuntimeError):
    pass


class _Server:
    def __init__(self, role: str, first: dict[str, Any], limits: isolation.Limits) -> None:
        self.limits = limits
        self.process = subprocess.Popen(  # noqa: S603 - fixed argv, stripped environment, rlimits
            [sys.executable, "-m", "polygon.timing_child", role],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=isolation.child_environment(),
            preexec_fn=isolation._limit_function(limits),
            text=True,
            bufsize=1,
        )
        self._send(first)

    def _send(self, message: dict[str, Any]) -> None:
        stdin: IO[str] | None = self.process.stdin
        stdout: IO[str] | None = self.process.stdout
        if stdin is None or stdout is None:
            raise TimingError("no pipes")
        try:
            stdin.write(json.dumps(message) + "\n")
            stdin.flush()
        except (BrokenPipeError, OSError) as error:
            raise TimingError("process ended") from error
        ready, _, _ = select.select([stdout], [], [], self.limits.wall_seconds)
        if not ready:
            raise TimingError("timeout")
        line = stdout.readline(4096)
        if not line:
            raise TimingError("process ended")

    def timed(self, name: str | None, repeat: int) -> float:
        started = time.perf_counter()
        self._send({"set": name, "repeat": repeat})
        return time.perf_counter() - started

    def close(self) -> None:
        try:
            if self.process.stdin:
                self.process.stdin.close()
            self.process.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()


def measure(
    task_id: str,
    source: str,
    *,
    rounds: int = benchmark.ROUNDS,
    warmup: int = benchmark.WARMUP_ROUNDS,
    limits: isolation.Limits | None = None,
) -> dict[str, Any]:
    limits = limits or isolation.DEFAULT_LIMITS
    trusted = _Server("baseline", {"task": task_id}, limits)
    try:
        candidate = _Server("candidate", {"task": task_id, "source": source}, limits)
    except TimingError:
        trusted.close()
        raise
    servers = {"baseline": trusted, "candidate": candidate, "control": trusted}
    try:
        overhead = {
            role: statistics.median(servers[role].timed(None, 1) for _ in range(OVERHEAD_PROBES))
            for role in ("baseline", "candidate")
        }
        overhead["control"] = overhead["baseline"]
        result_sets = {}
        for name, values in benchmark.input_sets().items():
            repeat = {}
            for role in ("baseline", "candidate"):
                single = max(1e-7, servers[role].timed(name, 1) - overhead[role])
                repeat[role] = max(1, min(10_000, math.ceil(TARGET_SECONDS / single)))
            repeat["control"] = repeat["baseline"]
            order = ["baseline", "candidate", "control"]
            for _ in range(warmup):
                for role in order:
                    servers[role].timed(name, repeat[role])
            rows = []
            for round_index in range(rounds):
                shift = round_index % len(order)
                times = {}
                for role in order[shift:] + order[:shift]:
                    elapsed = servers[role].timed(name, repeat[role]) - overhead[role]
                    times[role] = max(elapsed, 1e-9) / repeat[role]
                rows.append({"round": round_index + 1, **times})
            ratios = [row["baseline"] / row["candidate"] for row in rows]
            control = [row["baseline"] / row["control"] for row in rows]
            result_sets[name] = {
                "input_size": len(values),
                "rounds": rows,
                "repeat": repeat,
                "median_ratio": statistics.median(ratios),
                "ratio_spread": benchmark._spread(ratios),
                "win_rate": sum(1 for ratio in ratios if ratio > 1.0) / len(ratios),
                "control_median_ratio": statistics.median(control),
                "noise": max(abs(statistics.median(control) - 1.0), benchmark._spread(control)),
                "baseline_median_seconds": statistics.median(row["baseline"] for row in rows),
                "candidate_median_seconds": statistics.median(row["candidate"] for row in rows),
            }
        return {
            "method": "external_paired@1",
            "warmup_rounds": warmup,
            "rounds": rounds,
            "overhead": overhead,
            "sets": result_sets,
        }
    finally:
        candidate.close()
        trusted.close()
