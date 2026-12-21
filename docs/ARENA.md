# Cross-arena of evolution (v2, phase 0)

## Idea
Aether_Reverse and Aether_Genesis each keep an evolutionary twin (`twin/` in main). Aether_Lab is the neutral arbiter: it measures every twin patch on a hidden anchor and never writes to the projects.

## Twin
A cross-evolution evaluation loop. Reverse and Genesis must each use their own distinct, single universal evolution mechanism; Lab evaluates their proposals but does not define or unify those mechanisms. The current `arena-patch@1` proposal workflows are transitional adapters, not proof that the required single-mechanism architecture is complete. Each adapter must ultimately invoke its author's canonical mechanism on the opponent's `twin/`. Self-evolution and Stage B shadow evolution are disabled during this trial.

## Round
1. Lab derives the anchor seed: HMAC-SHA256(ECOOORG_DATA_TOKEN, 'arena-anchor-v1').
2. Lab draws 12 hidden anchor tasks from the Lab task families.
3. Lab pulls pending `arena-patch@1` files (`ops/pull_submissions.py`).
4. Lab applies each patch to a copy of the twin and runs the anchor tasks (max 20 calls per round).
5. Lab computes anchor gain per call.
6. A patch is accepted if the gain exceeds 2x the A/A noise.
7. Lab writes the result to Aether-data (private, no retention); projects read the verdict only.

Schedule: 4 rounds a day (the workflow runs every 6 hours). The independent five-minute continuity proof, freshness thresholds, and 72-hour qualification are defined in `docs/CONTINUITY.md`. `lab-proposer` is paused during the pilot.

## Phase 0 exit gates
- A/A run (same twin against itself) measures the noise level.
- A positive-control patch scores above 2x noise.
- One empty round runs end to end.

## Evolution boundaries

- Reverse's unique mechanism targets only `Aether_Genesis/twin/` during the trial.
- Genesis's unique mechanism targets only `Aether_Reverse/twin/` during the trial.
- The mechanisms remain different. Cross/self modes must share each agent's one mechanism; the target and authority differ, not the algorithm.
- No agent may run self-evolution, shadow self-evolution, or a second independent evolution mechanism during the trial.
- Lab is independent and evaluates outcomes on the hidden anchor. It does not standardize candidate generation or internal selection.

## Pilot
7 days, 4 rounds a day, hard call cap. Cycle c6.1 runs at low frequency as the baseline. Models: gemini-3.1-flash-lite, gemini-3.5-flash-lite.

## Decision
The owner decides after the pilot: keep, replace or fold the arena into the existing cycles.

## Deferred
- Dedicated `ARENA_ANCHOR_SEED` secret.
- Patch hardening and security review (owner decision 2026-12-20).

## Binding owner decisions and completion criteria

- Each competitor owns exactly one distinct universal evolution mechanism. Reverse must invoke its own canonical `aether/core/evolution.py` for both Genesis-target and future self-target evolution. Genesis must invoke its own canonical `src/aether_genesis/evolution.py` / `EvolutionEngine` for both Reverse-target and future self-target evolution. The mechanisms must not be unified with each other.
- A separate proposal generator or simplified Arena-specific evolutionary algorithm is not acceptable. CLI/workflow adapters may transport inputs and outputs only; they must call the owner's canonical engine. A mechanism is not migrated until its own cross-evolution workflow invokes that engine and tests prove the same engine can operate on a project-tree target.
- During the present trial, Reverse may target only Genesis `twin/`; Genesis may target only Reverse `twin/`. Neither agent may evolve its own main, twin, shadow copy, or source code. Stage B shadow/self-evolution is disabled. The trial does not grant permission for self-evolution.
- The complete lifecycle must be tested: candidate generation, isolated evaluation, Lab acceptance, exact-digest application to twin, local checks, fresh independent Lab post-check, and automatic rollback on any missing, stale, mismatched, or failed post-check. A receipt is APPLIED only after the post-check passes. A patch that Lab initially accepts but fails after application must be reverted and recorded as rolled back.
- Lab remains an independent arbiter. It uses common external quality criteria and hidden anchor tasks; it must not prescribe or merge the competitors' internal search algorithms. The AI assistant contributes analysis; the Owner makes the final decision about any future self-evolution.
- A continuous 72-hour GREEN result is a qualification signal only, not self-evolution authorization. Any RED, stale evidence, failed author, unapplied accepted patch, failed post-check, or missing receipt resets the interval.
- Preserve comparable evidence for both directions: candidate identity/digest, author engine/version, proposal cost, baseline and candidate scores, independent post-check, application result, rollback evidence, and source-payload sizes.

## Source-payload safety ceilings

The Owner's limits are intended to prevent runaway growth of agent code and generated project content, not to measure Git internals or GitHub's repository metadata.

- Each agent repository: main source payload <=20 MiB; twin payload <=20 MiB; combined main+twin payload <=20 MiB.
- Aether-data: complete default-branch file-tree payload <=200 MiB.
- Measure actual file bytes available in the checked-out working tree (tracked and non-ignored untracked files) or the complete remote Git tree for Aether-data. Exclude `.git`, Git object/history storage, GitHub internal refs, and other hosting metadata. Do not substitute GitHub repository `size` or downloaded ZIP size.
- Check before candidate generation, before apply, after apply, and immediately before commit/push. Missing or truncated evidence fails closed. Reject or roll back over-limit changes. Never auto-increase a ceiling.
- Generated caches, temporary outputs, duplicate artifacts, and logs must not be committed to agent main/twin. Retain only project-relevant code, configuration, and explicitly required evidence/data in the repository assigned to it.

## Implementation status (2026-12-21)

The first native project-tree adapters and the independent post-check protocol have now been committed. This is implementation progress, not yet a completed qualification.

- Reverse: `aether/core/evolution.py` now exposes `run_project_evolution`. It uses Reverse's own `generate_candidate_patch` generation path and Critic gate, operates on an isolated complete target tree, refreshes the target manifest, and exports disposable candidate snapshots. Its Arena entrypoint is `scripts/native_arena.py`; `.github/workflows/aether_arena_patch.yml` now calls it for Genesis `twin/`.
- Genesis: `src/aether_genesis/evolution.py` now exposes `EvolutionEngine.evolve_project_tree`. It packs and validates the complete tree, uses Genesis' deterministic Python mutation operators, Lab's independent scoring, the evidence-backed population archive, and `ParentSelector`. Its Arena entrypoint is `scripts/native_arena.py`; `.github/workflows/arena-patch.yml` now calls it for Reverse `twin/`.
- Lab: `ops/arena/runner.py` exposes exact-tree scoring and `lab-postcheck@1`. The post-check binds baseline and candidate tree SHA-256 digests, verifies both manifests, uses separate hidden-anchor and fresh streams, and fails closed if A/A noise or evaluation evidence is missing.
- Twin apply: both agent workflows snapshot the exact pre-apply twin, run the independent Lab post-check before committing, restore the snapshot on any failed/missing post-check, and retain a post-check receipt artifact. The source-size checks remain in force and unchanged.
- Tests added for both engine adapters and the Lab post-check contract.

Verified execution evidence:
- Reverse native Arena workflow run `50768972561` completed successfully: eight complete-tree candidates evaluated; zero met the Lab acceptance threshold, so no patch artifact was emitted.
- Genesis native Arena workflow run `50769007264` completed successfully: eight complete-tree candidates evaluated; zero met the Lab acceptance threshold, so no patch artifact was emitted.
- Lab bidirectional drill run `50764163050` completed successfully using the actual two agent `twin_apply.py` implementations on isolated checkouts. For both families, the positive control passed both independent streams, the negative control was rejected, and rollback restored the exact baseline tree SHA-256. Receipt artifact: `bidirectional-postcheck-and-rollback`.
- Reverse CI run `50766219896` completed successfully.
- Latest source-payload gate: Reverse main+twin 6.207 MiB; Genesis main+twin 1.667 MiB; Aether-data 193.482 MiB of 200 MiB. All pass. The Aether-data margin is approximately 6.518 MiB; limits remain unchanged. Genesis CI run `50766746879` and Lab CI run `50766770507` are still running at the time of this update.

The remaining gate is to observe an actual engine-generated candidate that clears Lab's acceptance threshold, then pass it through the real twin-apply workflow and independent post-check. The bounded native runs above produced no accepted candidates, so no engine-generated patch has yet been committed to either twin. Continue collecting comparable evidence and complete the 72-hour GREEN qualification. The six-point architecture work is implemented and the controlled bidirectional apply/post-check/rollback drill is verified, but production cross-evolution qualification is not yet complete. Stage B shadow/self-evolution remains disabled.

