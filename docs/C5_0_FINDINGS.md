# C5.0 "stable flow" — findings (2026-12-14 15:42 UTC – 2026-12-15 15:42 UTC)

Source: the `c5-ledger` branches of Aether_Reverse and Aether_Genesis (`cycles/c5.0-cycle-1`, 25 hourly samples, sampler `c5-flow-sample@1`), checked against the GitHub job records. Both projects ran their own mechanisms. C5.1 compares them on Aether_Lab tasks instead.

| | Aether_Reverse | Aether_Genesis |
|---|---|---|
| Attempt lane | `aether_test_evolution.yml` | `development-evolution.yml` (Stage A matrix) |
| Reported stability (hours with a successful run) | 24 / 24 | 24 / 24 |
| Runs that actually did work | 12 of 42 (the other 30 were skipped by the actor guard) | 28 of 29 |
| Real stability | about 6 / 24 hours; longest gap about 11 hours | 24 / 24; longest gap 60 min |
| Attempts / accepted / distinct accepted | 40 / 30 / 30 (no replays) | 1400 / 700 / 2 (99.7 % replays) |
| Proposal lane (model proposals) | `aether_pulse.yml`: 1 run in 24 h (cron every 30 min) | `gemini-research.yml`: 1 run in 24 h (cron every 12 h) |

What gave a stable flow: self-dispatching hourly chains (Genesis matrix, both lab-submission adapters, the C5 sampler). GitHub cron alone does not: it fired 1 of 96 Reverse attempt schedules, 1 of 48 Reverse pulse schedules and 1 of 2 Genesis research schedules.

What did not:
- Reverse's own attempt lane is not autonomous. Its actor guard (`github.actor == 'ecooorg'`, a safeguard, unchanged) skips every run started by a workflow token, so attempts happen only after owner pushes. The C5.0 sampler counted those skipped runs as successes. Fixed in the shared sampler (`c5-flow-sample@2`, Reverse 4.92, Genesis `2026-12-15-c5-guard-skipped-runs-1`).
- Genesis's matrix is deterministic by design: it replays the same two candidates every run, so it is a stable regression signal, not a search. Novelty comes only through its Aether_Lab adapter.
- Neither project's model-proposal lane ran more than once. Raising the Reverse pulse cadence changes production behaviour (model calls, memory growth), so it is left to the owner.

Consequence for C5.1: both projects' autonomous candidate flow runs through their hourly Aether_Lab adapters, so the lab comparison (`compare-c5.1.json`) is the fair measure.
