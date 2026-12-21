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
