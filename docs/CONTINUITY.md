# Cross-evolution continuity monitor — implementation contract

## Purpose

`ops/continuity_monitor.py` is read-only with respect to agent repositories. It queries author, Lab and apply workflow evidence, reads Arena results from private Aether-data, checks receiver receipts, and writes monitoring state under `Aether-data/arena/continuity/`.

A monitor result is a qualification signal only. It does not grant self-evolution or promotion authority.

## What the current monitor actually checks

The current implementation defines two directions in `ops/continuity_monitor.py::DIRECTIONS`:

- Genesis → Reverse: Genesis author workflow `arena-patch.yml`; family `reverse`; receiving repository Reverse; apply workflow `twin-apply.yml`.
- Reverse → Genesis: Reverse author workflow `aether_arena_patch.yml`; family `genesis`; receiving repository Genesis; apply workflow `twin-apply.yml`.

Freshness windows are defined in `LIMITS`: author 90 minutes, Lab 420 minutes, apply 180 minutes. The monitor requires a successful author workflow with an unexpired `arena-patch-report` artifact, a fresh successful Lab round, a fresh successful apply workflow, and a matching round receipt read from `twin/APPLIED.json`.

The receipt must identify the processed round. Accepted patches require an `applied` receipt naming an accepted patch; a round with no accepted patch requires `none_accepted`. Missing GitHub evidence, API errors, stale results, failed workflows or missing receipts are UNKNOWN/RED, never GREEN.

## Current integration defect

The current agent author workflows use isolated `arena_target/` directories. The Lab Arena workflow `.github/workflows/arena.yml` and the monitor still check out/read `twin/` paths; the monitor explicitly reads `twin/APPLIED.json`. Therefore the path and receipt contracts are not aligned.

Do not interpret a successful author run or a GREEN component workflow as a qualified end-to-end cycle. Do not claim `qualified_72h=true` until the producer, evaluator, receiver and monitor share one verified target/manifest/receipt contract and the monitor actually records the uninterrupted interval.

## Qualification

- Both directions must be GREEN at every check.
- Any non-GREEN result, stale or missing evidence, failed author/Lab/apply workflow, absent receipt or API error resets the interval.
- GitHub Actions schedules are best-effort; freshness is determined by observed timestamps, not assumed start times.
- A successful author run proves only that the author stage ran. It does not prove a useful candidate was generated or accepted.
- A Lab acceptance does not prove application. Application does not prove a successful post-check. A receipt is valid only when bound to the exact round, patch digest and target commit.

## Authority

Lab is the automated technical evaluator and owns its hidden-anchor verdict. The AI assistant may analyse evidence when the Owner requests it. The Owner's policy and promotion decisions are communicated through AI chat; the monitor does not infer approval from a Lab verdict or a workflow success.

No monitor state, 72-hour interval or Lab verdict authorizes self-evolution, Stage B execution or live-core modification. Each agent's configuration and safety gates remain controlling.
