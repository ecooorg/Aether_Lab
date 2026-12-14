"""Publish the task contract as data (``lab-tasks@1``) so projects can generate candidates without lab code."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__, tasks

SCHEMA = "lab-tasks@1"


def build() -> dict[str, object]:
    return {"schema": SCHEMA, "lab_version": __version__, "tasks": {
        t.id: {"description": t.description, "function": t.function, "output": t.output, "digest": t.digest(),
               "baseline": t.baseline_source(), "names": sorted(t.policy.names), "calls": sorted(t.policy.calls),
               "methods": sorted([list(m) for m in t.policy.methods]), "no_regression_sets": list(t.no_regression_sets),
               "syntax": "def, assignment, for, if/else, `not in`, calls, list literals, subscripts, return"}
        for t in tasks.REGISTRY.values()}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.out.write_text(json.dumps(build(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
