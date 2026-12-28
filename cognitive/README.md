# Aether Cognitive Engine (ACE)

## ACE package version

The package version is read from the repository-root `VERSION` file.

ACE is a CPU-oriented, symbolic-first research package for learning, verifying and reusing bounded skills. Its learning and evaluation loop does not require an external LLM. Candidate skills use a constrained DSL and deterministic interpreter; persistent state is managed by the evidence-backed ledger.

This file is the package metadata README required by `cognitive/pyproject.toml`. It is not an implementation-status report or task plan. Current implementation is determined from source, tests, workflow runs and exact-SHA evidence. Local execution tasks are maintained only in the repository-root `NEXT.md`.

## Status

ACE research is retired (Owner decision, 2026-12-25). The package code and its tests stay; its technical
contracts are archived in `ecooorg/Aether-data` under `archive/superseded-docs/Aether_Lab/`, its contributing and security
notes under `archive/documentation-cleanup/2026-12-28/Aether_Lab/`.

## Historical experiment reports

Versioned outputs from early learner and planner prototypes are preserved in private `ecooorg/Aether-data` under `archive/superseded-docs/Aether_Lab/cognitive/experiments/reports/`. They are historical evidence, not current benchmark baselines, runtime inputs or acceptance criteria. Active experiment configurations remain under `cognitive/experiments/configs/`.

## Verification

Run from the `cognitive/` directory:

```bash
python -m pytest -q tests
ruff check .
mypy ace
```

The test suite includes DSL safety, ledger integrity, world-model, planner, transfer, recovery, version-consistency and LLM-independence checks. Passing tests establish only the properties they execute; they do not authorize cross-project integration or production changes.
