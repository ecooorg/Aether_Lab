# Plan

Ordered phases. A phase is done when code, tests, docs and CI on the exact SHA agree.

| Phase | Content | Status |
|---|---|---|
| L0 | Neutral core: task registry (8 tasks from Evolution_Lab, 4 duplicate tasks dropped), submission contract, per-project trust policy, isolation, paired benchmark, evaluator, `lab-evidence@1` hash-chained ledger, CI | done (0.1.0) |
| L1 | Operations: `lab-ledger` branch, submission intake workflow (dispatch with a submission artifact), status summary per project and task, hourly conductor with minimum gap and stop rules | next |
| L2 | Lab generators: port the Evolution_Lab proposer and strategy meta-evolution (novelty fitness, 35% share cap), MAP-Elites archive; skip already-accepted digests before benchmarking; idle on saturation | open |
| L3 | Project adapters: Aether_Reverse submits its candidates; Aether_Genesis submits `deterministic_mutation`/`search` candidates only until its Stage B GO; both receive evidence. Needs the owner decision O-2 | open |
| L4 | Cognitive research: move ACE from Cognitive_Lab with git history as a `search` generator and a learning subject; library A/B on a fixed held-out set. Needs O-1 | open |
| L5 | Harder and architecture-relevant task families (multi-step, planning, memory, self-model probes) with held-out sets; cycle C5.1: both projects on the lab tasks | open |
| L6 | Owner retires Evolution_Lab and Cognitive_Lab to read-only (never deleted). Needs O-3 | open |

## Owner decisions

- O-1: license for Cognitive_Lab before ACE moves here. Recommended: the same license as Aether_Reverse, so the code can move both ways.
- O-2: amend Aether_Genesis AGENTS.md so Genesis may submit candidates to Aether_Lab and read lab evidence (no runtime dependency, no execution change). Recommended: yes; it is the only way Genesis can be compared fairly.
- O-3: when to freeze the old labs. Recommended: after C5.1 runs on this lab without blockers.
- Owner action (only the owner can do it): add the Gemini key secrets to this repository before L2.
