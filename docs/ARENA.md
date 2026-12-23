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
