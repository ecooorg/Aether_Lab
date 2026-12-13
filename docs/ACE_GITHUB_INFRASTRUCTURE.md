# GitHub infrastructure

Each run loads state, performs one bounded experiment and ends; no workflow waits or sleeps.

| Workflow | Trigger | Permissions | Purpose |
|---|---|---|---|
| `ace_ci.yml` | push, pull request, manual | `contents: read` | ruff, mypy, all tests, independence test under `env -i`, state validation |
| `ace_experiment.yml` | manual (inputs validated) | `contents: read`, `actions: write` only to dispatch | clone the ledger read-only without `.git`, run one experiment, upload artifact `ace-experiment-<run_id>`, dispatch the finalizer |
| `ace_finalize_ledger.yml` | manual dispatch from the experiment | `contents: write`, `actions: write` (only to dispatch the conductor) | the only writer of branch `ace-ledger`: checks the producing run (refused when it already ended without success; GitHub does not fire `workflow_run` for runs started with the workflow token, so the finalizer cannot wait for the producer's end), runs trusted code from `main`, `apply_delta`, commits, then dispatches the conductor (`force=false`) |
| `ace_evaluation.yml` | manual | `contents: read` | multi-seed comparison against baselines, report as artifact |
| `ace_compact_ledger.yml` | manual | `contents: write` | snapshot and prune old ledger entries, chain stays verifiable |
| `ace_reproducibility.yml` | manual | `contents: read` | re-run a recorded experiment, compare result digests |
| `archive_workflow_logs.yml` | hourly cron, manual | `contents: write`, `actions: read` | the only writer of branch `workflow-logs`: copies the full log of every completed run attempt to `workflow-logs/<workflow>/<YYYY-MM-DD>/<run_id>-a<attempt>-<conclusion>.log.gz` with a daily index; nothing is deleted. Script `.github/scripts/archive_workflow_logs.py` (from `main`), at most 200 downloads per pass |

## Why dispatch instead of `workflow_run`

In `Evolution_Lab` runs dispatched with the default token do not fire `workflow_run` triggers, so the ledger writer is started by an
explicit dispatch with the run id and checks that run itself. ACE uses the same pattern from the start.

## Rules

Actions are pinned to full commit SHAs; no secrets are used (the loop needs none); artifacts contain only the delta; the finalizer
never executes anything from the artifact except by reading JSON it then re-verifies. Tests check pinning, permissions, no `sleep`,
and that only the finalizer and compaction can write.

## Status

The workflows are written and statically checked by tests. **They have not run on GitHub yet.** First run order: `ACE CI`, then
`ACE Evaluation`, then `ACE Experiment` (which exercises the finalizer). Expect to fix small issues on the first real runs, as
happened with the Evolution_Lab ledger.

The ledger branch `ace-ledger` does not exist until the first finalize. `state/examples/ledger` is a real example produced by one
local run of the demonstrator.
