# Plan

Ordered phases. A phase is done when code, tests, docs and CI on the exact SHA agree.

| Phase | Content | Status |
|---|---|---|
| L0 | Neutral core: task registry (8 tasks from Evolution_Lab, 4 duplicate tasks dropped), submission contract, per-project trust policy, isolation, paired benchmark, evaluator, `lab-evidence@1` hash-chained ledger, CI | done (0.1.0) |
| L1 | Operations: `lab-ledger` branch, intake workflow (evaluate job without write rights, publish job that re-chains records and decides novelty once), status per project and task, reference smoke submissions | done (0.2.0) |
| L2 | Hourly session chain with watchdog; Gemini client (10 keys, rotating start key, two models); strategy meta-evolution (novelty fitness, 35% share cap); accepted sources stored on `lab-ledger` as parents and inspirations; known solutions skipped before benchmarking; one policy repair request; saturated tasks skipped, idle when all are saturated | done (0.3.0) |
| L3 | Pull intake: each session clones the projects' public `lab-submissions` branches read-only and evaluates at most 6 new files per project; `tasks.json` publishes the task contract. Reverse adapter (4.81): its Gemini layer plus the judge's verdicts on its earlier candidates. Genesis adapter: deterministic call-chain search, no execution, kind `search` | done (0.4.0) |
| L4 | ACE imported with its full history into `cognitive/` (git subtree); ACE tests in lab CI; `ace_bridge`: ACE synthesizes from reference examples, translates the DSL program into policy Python where possible (3 of 8 tasks today), kind `search`, project `lab` | done (0.5.0) |
| L5 | Six `solve` tasks that need state, memory or planning (max subarray, increasing run, LIS, bracket matching, run-length encoding, coin change), judged on correctness with hidden inputs drawn per run; per-project novelty; `compare.json` for C5.1; ACE library A/B workflow (4 arms x 5 seeds on `heldout_v1`) | done (0.6.0) |
| L5c | 0.7.0: structural novelty, cost per candidate with Wilson intervals, parent-side timing, self-model probe (Brier skill of each generator's acceptance forecasts), initiative probe (choice gain), generated task ladders (4 families x 4 levels), MAP-Elites niches for parents and inspirations, ACE translation into the solve policy for any DSL program | done (0.7.0) |
| A1 | External audit of 2026-12-14 (`archive/Aether_Lab_Audit.md`) applied: participant / research / control classes, controls never novel and never unlock levels, intake statuses and commit verification with provenance, real lab commit for ACE candidates, sources kept by manual intake, environment and per-set benchmark data in records, exhaustive small inputs, end-to-end test, ACE lint in CI, research protocol. Open: branch protection (owner setting), root license (owner decision), external checkpoints of the chain head, hardened sandbox, controlled task-selection experiments | done (0.9.0) |
| S1 | Hardened candidate sandbox (containers with no network, seccomp, read-only root, unprivileged user, or gVisor/Firecracker on disposable runners), as in Aether_Genesis's rootless Docker worker. Needed before the lab accepts submissions from outside ecooorg; not needed while only the two own projects and lab generators submit | planned (before any external participant) |
| X1 | Before C5.1: daily signed checkpoint of the evidence-chain head, self-model calibration per task class, metamorphic checks in evaluation | done (0.10.0) |
| C5.1 | 24-hour comparison of both participants on the same lab tasks, window 2026-12-15 15:42 UTC – 2026-12-16 15:42 UTC (`config/cycles.json`); every session publishes `compare-c5.1.json` on `lab-ledger` (records inside the window only). C5.0 findings: `docs/C5_0_FINDINGS.md` | running |
| T1 | Controlled task-selection experiment: each project runs two arms with equal call and token budgets — its own task choice (outcome predictor / M5 allocator) versus uniform random choice over the open tasks — on the same task pool, and the lab compares unique accepted candidates per call between arms with Wilson intervals. Shows whether initiative in choosing tasks actually pays off | planned (after C5.1) |
| L5b | ACE's experiment loop ported (0.8.0), off until the freeze; then `ace-ledger` is seeded from Cognitive_Lab and the loop is switched on | done (0.10.2) |
| L6 (projects) | Real mechanisms on the lab: Reverse 4.85 (outcome predictor for goal choice, predictor forecast, Reflexion lessons, independent critic), Genesis (M4 skill acquisition, M5 UCB budget allocation, call-chain search) | done |
| L6 | Evolution_Lab and Cognitive_Lab freeze automatically at 2026-12-15 15:42 UTC; afterwards ACE's experiment loop moves here (L5b). Archiving the old repositories on GitHub is optional and only the owner can do it | frozen 2026-12-15 15:42 UTC; archiving by the owner |

## Owner decisions (2026-12-14)

- O-1: Cognitive_Lab uses MIT, as Aether_Reverse (done in Cognitive_Lab 0.33.8).
- O-2: Aether_Genesis may submit to Aether_Lab and read its evidence; recorded in Genesis AGENTS.md and docs/INTEGRATIONS.md.
- O-3 (revised later on 2026-12-14): Evolution_Lab and Cognitive_Lab run their remaining experiments back to back and freeze at 2026-12-15 15:42 UTC (`stop_at` in their conductor configs: Evolution_Lab 4.100, Cognitive_Lab 0.33.10); their data is never deleted.
- Gemini: the owner added ten key secrets to this repository.
