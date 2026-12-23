# ACE architecture

ACE is one loop around three cooperating parts, a verifier that nothing bypasses, and an evidence ledger.

```
 goals (measurable gaps) -> planner (bounded search, hard constraints first)
        ^                        |
        |                        v
  world model  <----  experiment: CEGIS learning of one task under a candidate budget
 (facts, transitions)            |
        ^                        v
        +-----  verification (holdout, type, cost, preconditions) -> skill library -> ledger
```

## Modules

| Package | Responsibility |
|---|---|
| `ace/program_learning/dsl` | The only language candidates are written in. Typed, total, bounded. See "Candidate safety" below. |
| `ace/program_learning` | `synthesizer` (smallest program matching the examples, bottom-up with observational-equivalence pruning), `cegis` (propose, find a counterexample against the task checker, refine, repeat), `refinement`, `runner`. |
| `ace/world_model` | What ACE believes about tasks and about its own actions. See [ACE_WORLD_MODEL.md](ACE_WORLD_MODEL.md). |
| `ace/planner` | Generates learn actions, rejects those that violate hard constraints, scores the rest with an explicit utility, returns a plan with an explanation that lists rejected actions and why. |
| `ace/skill_library` | `Skill` schema, `SkillRegistry` (accepts only verified skills with an accepting decision), structural validation, precondition checks, independent re-verification. |
| `ace/verification` | `acceptance` (holdout policy), `invariants` (named postconditions, fail closed), `counterexamples` (find and shrink). |
| `ace/memory` | `ledger` (hash chain, trusted `apply_delta`), `snapshots` (compaction), `serialization` (canonical JSON, schema checker, migrations that refuse to guess). |
| `ace/core` | `cycle.run_cycle` (the 12-step loop), `limits`, `goals`, `interfaces`. |

## The cycle

`run_cycle` performs: (1) observe registry and world model, (2) generate goals from measurable gaps, (3) generate candidate actions,
(4) reject actions that break hard constraints, (5) estimate outcomes, (6) plan, (7) run the first action under its budget,
(8) verify the result on a holdout, (9) update the world model and record the prediction error, (10) store verified skills only,
(11) record evidence, (12) stop on a limit or when no goals remain. Every step is bounded by `Limits` (actions, candidates, wall
steps), and the result digest ignores the code SHA so the same run is comparable across commits.

## Candidate safety

Programs are text such as `(sum (@top3_desc (unique x)))`. The parser limits length (2000), node count (64) and depth (24); the type
checker rejects unknown operations, wrong arity, wrong types and parameters outside a fixed set; the interpreter counts steps and
bounds integers and list lengths. `@name` calls a library skill, resolved order-independently with cycle rejection. Nothing can
reach files, the network or processes, so a candidate cannot do more than compute a value or run out of budget.

## Relation to Aether

This section is the "reuse boundary" the proposal asked for. It is based on the module names visible in `Aether_Reverse` and
`Evolution_Lab` and on the project history; no code was imported, and each row is a hypothesis to check by reading the interface
before any integration.

| Aether concept (where it lives) | ACE counterpart | Reuse decision for now |
|---|---|---|
| goals and motivation (`core/goals.py`, `core/motivation.py`) | `core/goals.py`: goals are measurable gaps in the skill library | Same idea, simpler form. Align names; do not import. |
| prediction and prediction error (`core/prediction.py`, `outcome_predictor.py`) | `world_model/transitions.py`: Beta statistics, Brier score, calibration | Keep ACE's own; compare calibration numbers only in a separately scoped, evidence-backed experiment. |
| planner (`core/planner.py`) | `planner/`: utility with explicit terms, hard constraints first | Same shape. ACE's planner is the testbed for ideas that production may later adopt. |
| critic and safety gates (`core/critic.py`, `independent_critic.py`, `launch_gates.py`) | `verification/` and trusted `apply_delta` | ACE's trust rule is the same: the producer is never the judge. |
| hypergraph knowledge (`core/hypergraph.py`, `memory/knowledge_graph.json`) | `world_model/state.py` facts with kinds and evidence | Any future export is read-only and requires a separately approved field mapping; facts could be mapped to hyperedges. |
| SQLite archival memory (`memory/memory.db`) | hash-chained JSON ledger on a Git branch | Different medium on purpose (auditable in Git, no binary state). |
| evidence and reproducibility (`core/evidence.py`, `reproducibility.py`) | ledger entries, `reproduce` command, result digest | Compatible in spirit; verify field mapping before any separately authorized shadow-only exchange. |

From `Evolution_Lab` ACE takes engineering lessons, not code: one experiment per workflow run and no sleeping runners (event-driven
sessions), a trusted workflow as the only writer of a ledger branch, schema-validated idempotent ledger entries, benchmarks with
paired rounds and an explicit noise threshold, and a stop rule for repeated identical failures. ACE does not use Gemini or any
LLM; Evolution_Lab's proposal generator is not part of the learning loop.

## What ACE must never do

Change `Aether_Reverse` or `Evolution_Lab`, raise Aether's autonomy, touch `evolution_enabled=false`, hold production credentials,
run unrestricted code, or accept a skill on the producer's own say-so.
