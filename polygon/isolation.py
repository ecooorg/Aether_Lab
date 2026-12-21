"""Candidate execution in a separate, resource-limited process (ported from Evolution_Lab 4.99).

The parent never executes candidate code. The child gets a stripped environment, a scratch directory and rlimits. The
parent caps what it reads back and recomputes expected outputs with the task's independent reference, so a lying
child cannot make a candidate pass. This is a development boundary, not a hostile-code sandbox: it is used only for
generator kinds that the trust policy allows (config/projects.json).
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

MAX_OUTPUT_BYTES = 4 * 1024 * 1024
HIDDEN_FIXTURE_COUNT = 24


@dataclass(frozen=True)
class Limits:
    wall_seconds: float = 120.0
    cpu_seconds: int = 100
    memory_bytes: int = 768 * 1024 * 1024
    open_files: int = 32
    file_size_bytes: int = 0
    processes: int = 64


DEFAULT_LIMITS = Limits()


def hidden_fixtures(seed: int = 20261214) -> list[list[int]]:
    """Inputs the candidate never sees as text."""
    rng = random.Random(seed)
    fixtures: list[list[int]] = [[], [0], [7, 7, 7], [2**31, -(2**31), 0, 2**31]]
    for _ in range(HIDDEN_FIXTURE_COUNT):
        size = rng.choice([1, 2, 5, 20, 100, 400])
        span = rng.choice([3, 20, 1000, 10**9])
        fixtures.append([rng.randint(-span, span) for _ in range(size)])
    return fixtures


def _limit_function(limits: Limits) -> Callable[[], None]:
    def apply() -> None:
        import resource

        os.setsid()
        resource.setrlimit(resource.RLIMIT_AS, (limits.memory_bytes, limits.memory_bytes))
        resource.setrlimit(resource.RLIMIT_CPU, (limits.cpu_seconds, limits.cpu_seconds + 5))
        resource.setrlimit(resource.RLIMIT_NOFILE, (limits.open_files, limits.open_files))
        resource.setrlimit(resource.RLIMIT_FSIZE, (limits.file_size_bytes, limits.file_size_bytes))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        try:
            resource.setrlimit(resource.RLIMIT_NPROC, (limits.processes, limits.processes))
        except (ValueError, OSError):
            pass

    return apply


def child_environment() -> dict[str, str]:
    """Only what a Python child needs; nothing that looks like a credential."""
    env = {
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "LC_ALL": "C.UTF-8",
        "PYTHONPATH": str(Path(__file__).resolve().parents[1]),
    }
    if os.environ.get("LD_LIBRARY_PATH"):
        env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    return env


def run_child(
    payload: dict[str, Any], *, limits: Limits | None = None, command: list[str] | None = None
) -> dict[str, Any]:
    limits = limits or DEFAULT_LIMITS
    command = command or [sys.executable, "-m", "polygon.sandbox_child"]
    with tempfile.TemporaryDirectory(prefix="lab-candidate-") as scratch:
        try:
            completed = subprocess.run(  # noqa: S603 - fixed argv, no shell, stripped environment
                command,
                input=json.dumps(payload).encode(),
                capture_output=True,
                timeout=limits.wall_seconds,
                env=child_environment(),
                cwd=scratch,
                preexec_fn=_limit_function(limits),
                check=False,
            )  # noqa: PLW1509
        except subprocess.TimeoutExpired:
            return {"status": "failed", "reason": "wall_timeout", "limits": asdict(limits)}
    if len(completed.stdout) > MAX_OUTPUT_BYTES:
        return {"status": "failed", "reason": "output_too_large"}
    if completed.returncode != 0:
        return {
            "status": "failed",
            "reason": "killed_by_limit" if completed.returncode < 0 else "child_error",
            "stderr_tail": completed.stderr.decode("utf-8", "replace")[-500:],
        }
    try:
        answer = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "failed", "reason": "bad_child_output"}
    return answer if isinstance(answer, dict) else {"status": "failed", "reason": "bad_child_output"}


def verify_outputs(
    inputs: dict[str, list[int]], outputs: object, expected: Callable[[list[int]], object], kind: str
) -> list[dict[str, Any]]:
    """Compare the child's outputs with the independent reference; empty means verified."""
    if not isinstance(outputs, dict) or set(outputs) != set(inputs):
        return [{"input": "*", "problem": "output set does not match the inputs"}]
    problems = []
    for name, values in inputs.items():
        actual = outputs[name]
        typed = (
            type(actual) is int
            if kind == "int"
            else (isinstance(actual, list) and all(type(item) is int for item in actual))
        )
        if not typed or actual != expected(list(values)):
            problems.append({"input": name, "size": len(values), "problem": "differs from the independent reference"})
    return problems
