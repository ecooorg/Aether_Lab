# SIIE four-lane evaluation — Lab contract

## Authority

Aether Lab is the independent evaluator. It validates provenance, candidate-tree integrity, static structure and (only in a separately isolated evaluation stage) measured behavior. It never writes to agent repositories, never changes canonical twins, and never promotes candidates to live code.

## Canonical experimental targets

`arena_target/` is retired and MUST NOT be used. The only canonical experimental snapshots are:

- `twin_genesis/` — Genesis source snapshot.
- `twin_revers/` — Reverse source snapshot.

Both agents receive the same strategic package and each evaluates tasks against both twins. The four independent lanes are:

1. Genesis executor → `twin_genesis`.
2. Genesis executor → `twin_revers`.
3. Reverse executor → `twin_genesis`.
4. Reverse executor → `twin_revers`.

A lane is identified by executor, target twin, package ID, task ID, parent tree digest and candidate tree digest. The four lanes must remain independently traceable; no shared mutable working tree is permitted.

## Candidate lifecycle

1. Agent reads a pinned twin and emits an inert multi-file proposal.
2. Agent materializes the proposal as an isolated candidate snapshot under `artifacts/siie-candidates/<task-id>`.
3. The agent uploads the proposal, candidate manifest and snapshot as an Actions artifact. The baseline twin remains unchanged.
4. Lab downloads the artifact read-only and independently verifies schema, executor/target binding, source repository identity, path safety, complete file inventory, per-file SHA-256, candidate tree digest and receipt.
5. Lab emits an immutable verdict bound to the exact artifact, Lab revision and evaluator version.
6. Only candidates that pass independent static validation may proceed to a separately authorized sandbox evaluation. Static validation is not evidence of behavioral improvement.
7. Behavioral evaluation must use an isolated environment with no secrets, no write access to agent repositories, bounded resources and a fresh hidden task stream. Candidate code MUST NOT run in the Lab control process.
8. Lab records measurements, failures, baseline/candidate digests and verdict in private Aether-data. A rejected or inconclusive candidate is not applied.

## The behavior exam (`agent-exam-v2`)

`ops/siie/behavior.py`, workflow `siie-behavior-evaluate.yml`. The candidate and the twin it started from sit the same exam at the same time, each in its own container. The seed is drawn when the run starts and published in the verdict, so no task is ever used twice.

| Agent | Component | What one task is worth |
|---|---|---|
| Genesis | `families`: list problems of the Lab's families with new parameters | 1, 1/2 or 1/3 for the place of the first correct program among three |
| Genesis | `composed`: list problems composed at random from a small grammar | the same |
| Genesis | `solving`: both kinds together (200 tasks per set) | the same |
| Genesis | `parents`: choosing a parent from a population | the hidden value of the chosen parent |
| Reverse | `choice`: picking 60 tasks in a simulated Lab with late verdicts | share of submissions that were accepted and new |
| Reverse | `archives`: predicting outcomes in synthetic archives | minus the forecast error |
| Reverse | `history`: predicting Reverse's own real submissions in time order | minus the Brier score of ten consecutive records |

A component is *better* when a one-sided sign-flip permutation test on the per-task differences passes, and the mean gain reaches the component's minimum, on two independent task sets (`screen`, then `confirm`). It is *worse* when the opposite test gives p <= 0.05 on either set. `IMPROVED` needs one better component and no worse one. `families` and `composed` alone can only veto: they measure one ability, judged together as `solving`. Equal behavior gives exactly zero difference. The real history is the only material that repeats, so it needs p <= 0.005.

Entry points a twin must keep: Genesis `scripts/lab_submit.solve` and `evolution.ParentSelector`; Reverse `scripts/lab_submit.choose_task` and `forecast`, and `outcome_predictor.predict`. Everything else a candidate changes counts only through them. Not covered: anything that needs a model call (Reverse's generation and critic), because the containers have no network and no keys.

Verdicts are kept in `lab/siie-verdicts/` of Aether-data, one per candidate tree. The decision rule was adjusted once, after a trial on development seeds and before the first real candidate (`families` and `composed` were joined into `solving`). A tree that was judged once is refused a second exam: the run ends green with the status `REFUSED`, which promotes nothing.

## The post-check of a promoted twin

Owner decision 2026-12-24. `siie-post-check-watch.yml` looks hourly for promotion receipts that are `pending` in both agents' repositories and starts `siie-behavior-evaluate.yml` with `post_check`. The check takes the twin from the agent's `main` and the twin as it was before the promotion, and answers

- `FAILED` when the files are not exactly the judged candidate, the twin does not answer, or any component is *worse* on newly drawn tasks;
- `PASSED` otherwise. `gain_repeated` says whether the improvement showed again; it is not demanded, because a small real gain often misses the threshold in one repeat.

An unfinished check gives no answer. The agent undoes a promotion without a pass after 48 hours. Answers are the artifact `siie-post-check-<tree>` and `<tree>-post-check-<run>.json` beside the verdicts. The post-check can only undo a promotion, so it is no second chance for a candidate.

## First controlled run

The first run is a four-lane canary, not a 200-task batch. Each lane must have one unique task ID and its own immutable artifact. The initial Lab gate is structural/static and does not execute candidate code. A lane with missing artifact, stale parent digest, mismatched twin identity, unsafe path, syntax/format failure or digest mismatch is rejected fail-closed.

See [CONTINUITY.md](CONTINUITY.md) for the evidence-chain and verdict semantics.

## Safety

- No candidate modifies either canonical twin.
- No candidate executes during proposal generation or static validation.
- No agent live source is modified.
- Lab has read-only access to agent artifacts and no permission to write agent repositories.
- No automatic promotion, self-evolution enablement, production deployment or authority escalation.
- `arena_target/` and its historical receipts are not SIIE evidence.
