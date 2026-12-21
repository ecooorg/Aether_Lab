# Cross-arena of evolution (v2, phase 0)

## Idea
Aether_Reverse and Aether_Genesis each keep an evolutionary twin (`twin/` in main). Aether_Lab is the neutral arbiter: it measures every twin patch on a hidden anchor and never writes to the projects.

## Twin
A self-improvement loop in Python only. It proposes patches as `arena-patch@1` files, uploaded as artifact `lab-arena-patches` by the project's submission workflow (the existing `lab-submission@1` intake channel).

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

## Pilot
7 days, 4 rounds a day, hard call cap. Cycle c6.1 runs at low frequency as the baseline. Models: gemini-3.1-flash-lite, gemini-3.5-flash-lite.

## Decision
The owner decides after the pilot: keep, replace or fold the arena into the existing cycles.

## Deferred
- Dedicated `ARENA_ANCHOR_SEED` secret.
- Patch hardening and security review (owner decision 2026-12-20).
