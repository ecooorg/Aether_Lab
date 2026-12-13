# Contributing

Work happens on `main` in small, verified steps. Language: the application, its output, the documentation and every repository file, code, comment and commit are in English; chat with the owner is in Russian or English, the language the owner writes in (owner, 2026-12-13). The owner is in Zurich, Switzerland (Europe/Zurich, UTC+1 in winter, UTC+2 in summer): give the owner times in Zurich time and say so; stored timestamps and schedules stay in UTC.

## Before every push

```bash
ruff check .
mypy ace benchmarks
python -m pytest -q tests
python -m ace validate-state --dir state/examples/ledger
```

## Rules that protect the project

1. **No external LLM or network in `ace/` or `benchmarks/`.** A test (`test_llm_independence.py`) enforces this and CI runs it with
   every credential removed.
2. **No runtime dependencies** without owner approval. Dev tools are pinned in `pyproject.toml`.
3. **Never weaken verification** to make a result pass: acceptance policy, holdout size, the trusted re-verification in
   `ace/memory/ledger.py`, DSL limits, or workflow permissions. A change that tightens them needs a test; a change that loosens them
   needs the owner.
4. **Never edit `state/` of a real ledger by hand.** The ledger branch `ace-ledger` is written only by `ace_finalize_ledger.yml`.
5. **Do not weaken, skip or delete tests.** If an expectation changes, say so in `CHANGELOG.md`.
6. **No secrets** in the repository or logs. A test scans for common key formats.
7. **Do not change `Aether_Reverse` or `Evolution_Lab` from here.** Integration is shadow-only and is a roadmap item (ACE-4).
8. Bump the version by 0.1 for each documentation or product-code change: `ace/__init__.py`, `pyproject.toml`, `CHANGELOG.md`.

## Adding a task family

Add a `Task` to `benchmarks/task_families/__init__.py` with a checker that is independent of the DSL, then run the evaluation and
commit the new report. A task whose answer can be read off the examples without learning does not belong in the benchmark.

## Reports to the owner

Owner rule of 2026-12-12: reports are extremely short and concrete: a few sentences on the work done, very short next steps, owner actions only when needed. If every task of the stage was completed without remarks, write only that all planned work is done. Details belong in the repository documents.

## Unattended runs

Owner rule of 2026-12-12, quoted: "Испытания должны проходить автономно, а ты должен анализировать результаты только после моего запроса. тратить лимиты на очень частый анализ - непродуктивно." Conductor, experiments and finalizers run unattended. An assistant records the run ids it started and ends its pass; it does not poll or analyse runs until the owner asks. After its own push it may look once at ACE CI on that exact SHA and fixes forward a red `main` it caused.
