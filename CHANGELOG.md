# Changelog

## 0.2.0 - First GitHub run of ACE CI

- ACE CI run `48950695535` (on `2e9b45f`) failed at the type check: two mypy 1.13 errors in `benchmarks/baselines/__init__.py` (a lambda returning `int` for a list type, an optional default). Fixed; local ruff 0.8.4, mypy 1.13.0 and pytest 8.3.4 (the CI pins) now pass. Earlier local runs used newer tools.

## 0.1.0 - ACE-0 vertical slice

- DSL (25 typed operations, hard limits), synthesizer, CEGIS loop with shrunk counterexamples.
- World model (facts with promotion rules, hierarchical Beta transition statistics, calibration, constraints).
- Bounded planner with explicit utility terms; hard constraints (including no repeat of an exhausted budget) before ranking.
- Skill library with preconditions and independent re-verification; acceptance policy (100-case holdout, accuracy 1.0).
- Hash-chained ledger, trusted `apply_delta`, compaction; JSON schemas; CLI.
- Benchmarks: six task families, leak-free splits, baselines and ablations; baseline report in `experiments/reports/`.
- Six workflows (CI, experiment, finalize, evaluation, compaction, reproducibility), pinned and least-privilege. Not yet run on GitHub.
- Removed an empty `.github/workflows/main.yml` (blank file added through the web UI; an empty workflow is invalid).
- 143 tests (unit, integration, security, regression).
- Found by the benchmark and fixed with a regression test: skill signatures depended on alphabetical order. Found while writing
  security tests and fixed: `apply_delta` did not refuse a stale input head, a repeated run id or unexpected files.
