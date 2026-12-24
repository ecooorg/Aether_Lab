# Research protocol

Rules by which Aether Lab answers one question: did a participant really do better than another under comparable conditions. This is the current Lab-specific evaluation protocol; dated audit reports and phase snapshots are historical evidence, not operating instructions.

## Roles

- **Participants** — the architectures being compared: `aether_reverse`, `aether_genesis` (`role` in `config/projects.json`). Only participants are ranked.
- **Research generators** — lab tools that produce candidates: the lab proposer (Gemini with strategy meta-evolution) and ACE. Reported apart, never ranked against participants.
- **Controls** — every candidate of generator kind `reference` (known solutions). A control is never novel, never opens a ladder level and never enters a ranking; it only shows that the pipeline works.

## Experiment and success

An experiment is one evaluated submission. It succeeds when the verdict is `accepted` and the record is `novel`: for speed tasks the first acceptance of a candidate structure within its class (participants against participants, research against research), for solve tasks the first acceptance by that project. Refused, failed and malformed results are never successes and are counted apart.

## Evidence and provenance

Every record binds: task id and digest, candidate sha256 and structural digest, project, commit, class, generator (kind, name, cost, strategy), prediction, evaluator version, hidden-input seed and validation scope, environment (Python, platform, runner, run id, lab commit), verdict and reasons, benchmark summary per input set. Submissions from projects also carry provenance written by the lab, never taken from the file: repository, ref `main` and the confirmation that the commit is in the history of `main` (GitHub compare). A submission whose commit is not on `main` is refused; when GitHub cannot be asked, the file waits for the next session instead of being evaluated unverified. Manual intake applies the same check. Accepted sources are stored under `candidates/` in the private `Aether-data/lab/lab-ledger/` store. Lab workflows use `ops/store.py` to materialize a local `data/lab-ledger/` working copy and safely write it back. The private ledger is hash-chained and append-only; publication re-chains fresh records and decides novelty once.

## Correctness

Correctness is recomputed by the lab with an independent reference on hidden inputs: sampled from a per-run seed (the evaluating run id) plus every list of length at most 3 over a small domain. That is testing, not formal verification, and records say so.

## Speed

Timing is taken by the parent from outside two processes (a trusted baseline process and the candidate process), with measured overhead subtracted, interleaved rounds, a control run of the baseline against itself and a noise floor; per-set medians, spreads and win rates are stored. A speed claim needs every set above max(10%, 3x noise) and a win rate of at least 0.9.

## Comparability

All participants see the same tasks (`tasks.json`), the same judge and the same per-session intake cap (`intake_per_project`), taken from the newest submission run backwards. Cost is reported per record (requests, tokens, seconds), and comparisons report novel per attempt with 95% Wilson intervals and novel per 1000 tokens or per search hour. A difference whose intervals overlap is not a result.

## Descriptive signals

`choice_gain` (novel rate against an even spread over the touched tasks) and the self-model skill (Brier skill of a generator's own acceptance forecasts against its base rate) are descriptive. A claim about task selection needs a controlled comparison with equal budgets and several independent runs; a claim about self-knowledge needs calibration per task class and on unseen tasks.

## Reproduction

Every verdict can be replayed: lab commit, task digest, candidate source, seed and environment are recorded. Workflow logs are archived in private `Aether-data/logs/Aether_Lab/workflow-logs/`; there is no `workflow-logs` data branch.

## Limits

The isolation is a development boundary, not a hostile-code sandbox. Lab and ACE stores are folders in private Aether-data, not branches. Daily signed chain-head checkpoints are stored under `Aether-data/lab/lab-ledger/checkpoints/` and verified against earlier checkpoints. The hash chain and checkpoints provide tamper evidence; they do not replace GitHub branch protection.

## Promotion

The lab never changes a project. A lab result is evidence for a project's own gates and for the owner; production promotion needs the project's tests, security review, a rollback path and the owner's decision.
