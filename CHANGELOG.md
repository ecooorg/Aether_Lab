# Changelog

## 0.3.0 — Phase L2: hourly proposer sessions

- `lab-session.yml`: propose (Gemini keys, no candidate execution) → evaluate (no secrets, read-only) → publish (re-chain, store accepted sources, append `sessions.jsonl`) → dispatch the next session one gap (60 min) after this slot. `lab-watchdog.yml` restarts a broken chain.
- `polygon/gemini.py`: keys `GEMINI_API_KEY` and `_1`…`_9`; the starting key rotates per request to spread quota; fallback to the second allowed model; sanitized errors.
- `polygon/strategy.py`: Thompson sampling over strategy genomes, fitness = novel accepted per attempt, 35% share cap after 100 trials.
- `polygon/propose.py`: saturated tasks (no novel acceptance in the last 12 executed records) are skipped; a known accepted solution is never sent to the benchmark; one repair request on a policy error.
- Evolution_Lab follow-ups LAB-N1 (dedupe before benchmark) and LAB-N2 (idle on saturation) are implemented here.

## 0.2.0 — Phase L1: intake and the lab-ledger branch

- `lab-intake.yml`: the evaluate job runs the candidate with a read-only token and no secrets and writes a fresh ledger; the publish job never runs candidate code, verifies that ledger and re-chains its records onto `lab-ledger` (`polygon/publish.py`), recomputing `novel` against the published state, with retries on concurrent pushes.
- `polygon/status.py`: `status.json` per project and task (attempts, accepted, novel, refused, failed).
- Reference submissions in `examples/` as pipeline smoke tests.
- Owner decisions O-1 to O-3 recorded in `docs/PLAN.md`; the hourly conductor moves to L2 because it needs a generator.

## 0.1.0 — Phase L0: neutral core

- Owner request 2026-12-14: one shared proving ground for Aether_Reverse and Aether_Genesis, with no copy of either project's code.
- Task registry with eight list tasks and lab-owned slow baselines, ported from Evolution_Lab 4.99; four tasks that were behavioural copies of `dedupe_stable` were dropped.
- `lab-submission@1` contract and per-project trust policy: Aether_Genesis model-generated candidates are refused until its Stage B GO.
- Isolation, paired interleaved benchmark (with the dense-set no-regression rule), parent-side correctness against an independent reference.
- `lab-evidence@1` hash-chained ledger; success counts only novel accepted candidates.
