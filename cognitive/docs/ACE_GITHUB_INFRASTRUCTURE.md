# GitHub infrastructure

Each run loads state, performs one bounded experiment and ends. No workflow waits for another workflow to do something; the only
exceptions are the finalizer, which waits (at most 15 minutes, `gh run watch`) for the experiment that dispatched it, and the
watchdog, which sleeps once (see below).

| Workflow | Trigger | Permissions | Purpose |
|---|---|---|---|
| `ace_ci.yml` | push, pull request, manual | `contents: read` | ruff, mypy, all tests, independence test under `env -i`, state validation |
| `ace_conductor.yml` | cron `41 */6 * * *`, after `ACE CI` on `main`, manual (`force`, `recover`) | `contents: read`, `actions: write` only to dispatch | decides from `.github/ace-conductor.json` and the recent runs whether to start one more experiment (budgets, failure streak, manual stop, ledger size), starts `ACE Experiment`, and starts the watchdog when none is queued or running. Code: `ace/conductor.py` |
| `ace_watchdog.yml` | dispatch only (by the conductor and by itself) | `contents: read`, `actions: write` only to dispatch | one `sleep 1200`, then dispatches the conductor with `recover=true` and arms the next watchdog (the decision `rearm_watchdog` from `ace/conductor.py`). It restarts the loop after a stop without relying on the cron. Policy test allows `sleep` in this file only |
| `ace_experiment.yml` | manual or from the conductor (inputs validated) | `contents: read`, `actions: write` only to dispatch | clone the ledger read-only without `.git`, run one experiment, upload artifact `ace-experiment-<run_id>`, dispatch the finalizer |
| `ace_finalize_ledger.yml` | manual dispatch from the experiment | `contents: write`, `actions: write` (only to dispatch the conductor) | the only writer of branch `ace-ledger` besides compaction: waits for the producing run to complete (`gh run watch`, up to 15 minutes) and requires `completed success` before reading the artifact, before `ace finalize` and before the push; runs trusted code from `main`; `apply_delta` writes skills, world model, entry and `head.json` in one transaction; commits; then always dispatches the conductor (`force=false`). GitHub does not fire `workflow_run` for runs started with the workflow token, hence the dispatch |
| `health-check.yml` | every three hours (repository root `.github/workflows/`), manual, and started by the conductor when the last run is older than 50 minutes | `contents: read`, `actions: write` (only to start the log archive when it is stale), `issues: write` | checks that the experiment loop really runs (recent successful Experiment, Finalize, Conductor and Watchdog runs, fresh `ace-ledger`, `ace validate-state` on the ledger, no red workflow, the other repositories' checks alive) and writes every value to the job summary. A failed check opens one issue labelled `health` that mentions the owner, so GitHub sends an e-mail; the issue closes itself on recovery. Code `scripts/health_check.py`, rules `.github/health-check.json` |
| `ace_evaluation.yml` | manual | `contents: read` | multi-seed comparison against baselines, report as artifact |
| `ace_compact_ledger.yml` | manual | `contents: write` | folds old entries into a snapshot and removes the loose files in one transaction (since 0.31); the chain stays verifiable. Same concurrency group as the finalizer |
| `ace_reproducibility.yml` | manual | `contents: read` | re-run a recorded experiment, compare result digests |
| `archive_workflow_logs.yml` | hourly cron, manual | `contents: write`, `actions: read` | the only writer of branch `workflow-logs`: copies the full log of every completed run attempt to `workflow-logs/<workflow>/<YYYY-MM-DD>/<run_id>-a<attempt>-<conclusion>.log.gz` with a daily index; nothing is deleted. Script `.github/scripts/archive_workflow_logs.py` (from `main`), at most 200 downloads per pass |

## Writes to the ledger branch

Skills, `world_model.json`, the entry file and `head.json` change together (`ace/memory/transaction.py`): files are staged under
`.tx/`, a manifest with SHA-256 hashes is renamed into place (the commit point), the files are moved, deletions (compaction) come
last, `.tx` is removed. A crash before the commit point changes nothing; after it, `Ledger.recover()` finishes the write. Every load
checks that stored skills and the world model match the digests recorded in the chain, and `validate-state` also reports a missing
or malformed `head.json` (0.32).

## Limits and recovery of the loop

`.github/ace-conductor.json`: at most 700 experiment runs per 24 hours, 3000 ledger entries, a failure streak of 3 stops the loop
(failed finalizations count). A scheduled or watchdog run uses `recover`: one probe experiment per 20-minute cooldown, given up after
12 failures in a row. A manual stop (last run cancelled), `enabled: false` and the budgets are never overridden; the owner resumes with
`force=true`. Edit the file only inside its documented bounds (1000 runs, 5000 entries).

## Health check and e-mail

The owner's e-mail is not stored in the repository: GitHub sends the mail to the address in the account settings (Settings -> Notifications -> Default notifications email, verified under Settings -> Emails). Issues and mentions must stay enabled there (Notifications -> Subscriptions: Email). The same file is used in all three repositories; each one also checks that the others' health checks ran, because a dead check cannot report itself.

## Why dispatch instead of `workflow_run`

Runs dispatched with the default token do not fire `workflow_run` triggers (observed in `Evolution_Lab`), so the ledger writer is
started by an explicit dispatch with the run id and checks that run itself.

## Rules

Actions are pinned to full commit SHAs; no secrets are used (the loop needs none); artifacts contain only the delta; the finalizer
never executes anything from the artifact except by reading JSON it then re-verifies. Tests check pinning, permissions, that
`sleep` appears only in `ace_watchdog.yml`, and that only the finalizer and compaction can write the ledger.

## Status

All workflows have run on GitHub; the loop runs unattended under the conductor and the watchdog. Current test and CI results are not
copied into this file: read the latest `ACE CI` run. `state/examples/ledger` is a real example produced by one local run of the
demonstrator.
