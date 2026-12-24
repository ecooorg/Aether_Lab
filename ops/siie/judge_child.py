"""Runs inside its own disposable container: executes submitted list programs on the hidden inputs.

One JSON line in: {"source", "function", "inputs"}. One out: {"outputs": [...]} or {"error": ...}. The caller has
already checked the source against the Lab's syntax policy; here every program also gets its own process, a CPU
limit and only the allowed builtins. Right answers are never sent here.
"""
import json
import os
import resource
import sys

ALLOWED = ("range", "len", "min", "max", "sorted", "set", "list", "abs", "enumerate", "sum", "reversed", "int", "bool")
SAFE = {name: getattr(__builtins__, name) for name in ALLOWED}
CPU_SECONDS = 5


def answer(request: dict) -> dict:
    space = {"__builtins__": SAFE}
    exec(compile(request["source"], "candidate.py", "exec"), space)  # noqa: S102 - policy-checked, contained
    outputs = [space[request["function"]](list(values)) for values in request["inputs"]]
    return {"outputs": [value if type(value) is int else None for value in outputs]}


def main() -> None:
    for line in sys.stdin:
        read, write = os.pipe()
        child = os.fork()
        if child == 0:
            os.close(read)
            resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
            try:
                made = answer(json.loads(line))
            except BaseException as error:  # noqa: BLE001 - any failure of a submitted program is its answer
                made = {"error": type(error).__name__}
            os.write(write, json.dumps(made).encode()[:60000])
            os._exit(0)
        os.close(write)
        with os.fdopen(read, "rb") as stream:
            text = stream.read()
        os.waitpid(child, 0)
        try:
            made = json.loads(text)
        except ValueError:
            made = {"error": "killed_by_limit"}
        sys.stdout.write(json.dumps(made) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
