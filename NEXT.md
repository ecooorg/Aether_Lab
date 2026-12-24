# Aether Lab — NEXT

## 1. Strategic alignment

- Cross-project milestone sequence: [AETHER_DEVELOPMENT_ROADMAP.md](https://github.com/ecooorg/Aether/blob/main/AETHER_DEVELOPMENT_ROADMAP.md).
- Canonical ecosystem task/status ledger: [AETHER_EXECUTION_REGISTER.json](https://github.com/ecooorg/Aether/blob/main/AETHER_EXECUTION_REGISTER.json). This file owns stable task IDs, cross-project dependencies, accepted statuses and evidence references; this NEXT remains the project-owned execution queue.
- Ownership and traceability contract: [EXECUTION_ARCHITECTURE.md](https://github.com/ecooorg/Aether/blob/main/docs/EXECUTION_ARCHITECTURE.md).
- Lab mission, neutrality, safety and authority boundaries: this repository's `AGENTS.md`.
- Genesis and Reverse are independent competitors pursuing the same self-improvement objective from different architectural foundations. Lab applies comparable external evaluation; it does not prescribe, merge, standardize, select, promote or terminate either mechanism.
- `docs/PLAN.md` is intentionally absent and MUST NOT be recreated. Shared cross-project milestones belong in the central Aether Roadmap; this file contains only Lab's local execution queue.
- Candidate-level evaluation is not whole-agent evaluation. A public benchmark suite is not a hidden or confidential holdout.

## 2. Current state

Checked against code and live runs on 2026-12-24. The product version is in root `VERSION`.

- Hourly sessions, intake (12 submissions per project, newest run first), evidence chain, signed daily checkpoint and the ACE loop run. The ACE loop had stood still from 2026-12-21 to 2026-12-24 because of the old 200 MiB store limit.
- The evolution exam `agent-exam-v2` (`ops/siie/`, `docs/ARENA.md`) compares a twin candidate with its parent through the agents' real entry points on tasks drawn anew for every run, in containers without network or secrets. This is a first whole-agent measurement for the parts that need no model call. Verdicts are kept in `lab/siie-verdicts/` of Aether-data. Promoted twins are checked again (`docs/ARENA.md`).
- `polygon/varied.py` adds eight task families with structures of their own; `tasks.json` publishes the exact syntax allowlists.
- `polygon/agent_capability.py` defines the 20-category whole-agent contract. No adapter for it exists and ECI stays unavailable without independently validated calibration. `config/agent-capability-suite.json` is a public baseline, not a hidden holdout.
- `ops/arena/receipt_continuity.py` verifies receipt chains of the retired Arena path; it does not establish an accepted round or a 72-hour qualification.

## 3. Current development phase

- Complete Lab's independent whole-agent evaluation, cross-platform contract verification and evidence/continuity work.
- Preserve strict neutrality: identical tasks, scoring, budgets and comparable tools; no competitor-specific hidden advantage.
- Continue to treat missing, stale, incomplete or unverifiable evidence as non-passing.
- Preserve Stage B NO-GO and project-specific candidate execution trust policy. Lab does not grant execution or promotion authority.

## 4. Active work packages

### Package L1 — Complete paired whole-agent evaluation and calibrated ECI

**Priority:** P0. **Status:** partial.

- [ ] Implement runtime adapters for both complete agents; candidate-level submissions are insufficient. Partly done: the evolution exam drives both agents' entry points; the 20-category suite has no adapter.
- [ ] Execute reproducible paired benchmarks across all 20 capability categories using identical task definitions, inputs, budgets, tools, evaluator and baselines.
- [ ] Calibrate ECI only after minimum independent sample and validation requirements are met.
- [ ] Publish category and aggregate scores, process/result scoring, sample sizes, baseline, methodology, confidence intervals where applicable and limitations.
- [ ] Keep ECI unavailable when calibration evidence is missing, stale, mixed-baseline or invalid.

### Package L2 — Independently verify routing, roles and lifecycle

**Priority:** P1. **Status:** not verified end to end.

- [ ] Independently validate MR0–MR3 model registry, routing, adaptive optimization and no-silent-downgrade behavior in both platforms.
- [ ] Verify all seven role contracts, permissions and distinct runtime responsibilities in Genesis and Reverse.
- [ ] Exercise the real Coordinator → Researcher → Strategic Architect → Critic → Engineer → Evaluator → Critic → Coordinator lifecycle.
- [ ] Verify receiver-validated handoffs, rejection/rework, timeouts, retries and fail-closed behavior using real interfaces.

### Package L3 — Complete independent receiver-side revalidation

**Priority:** P1. **Status:** contract and Arena post-check protocol exist; complete transfer acceptance remains open.

- [ ] Independently validate patches, knowledge, hypotheses, artifacts and research results at the receiving platform.
- [ ] Verify source identity/revision, digest, schema, compatibility, dependencies, baseline/environment, semantics, security, tests, evaluator evidence and rollback.
- [ ] Verify all persisted decisions: ACCEPTED, ACCEPTED_WITH_LIMITATIONS, REJECTED, NEEDS_REVIEW and receipt-backed ROLLED_BACK.
- [ ] Add negative tests for corruption, stale baseline, source substitution, incompatible schema, malicious/invalid artifact, false claim, conflict, failed tests and rollback.

### Package L4 — Enforce evidence traceability

**Priority:** P1. **Status:** registry and matrix exist; automated end-to-end enforcement is incomplete.

- [ ] Enforce Requirement → Design → Implementation → Test → CI → exact SHA → Artifact → Independent Validation → Final Status.
- [ ] Detect missing, stale, mismatched, corrupted and fabricated evidence.
- [ ] Bind evidence to repository, exact SHA, requirement/component IDs, artifact digest, test/CI IDs, provenance, timestamp, result and independent validation.
- [ ] Prevent DONE without implementation, passing exact-SHA checks and required independent evidence.

### Package L5 — Qualify bidirectional Arena continuity

**Priority:** P0. **Status:** verifier and workflows exist; fresh accepted evidence and uninterrupted qualification remain open.

- [ ] Complete fresh exact-SHA verification for both Arena directions.
- [ ] Require accepted results, receiver post-check receipts and matching target/result digests for both platforms.
- [ ] Run the uninterrupted 72-hour GREEN monitor interval; do not infer qualification from aligned paths or a successful component workflow.
- [ ] Keep `qualified_72h=false` until the complete evidence window is independently verified.

### Package L6 — Preserve ACE's independent research line

**Scope:** ACE-specific research tasks only. This package does not authorize integration, candidate execution outside existing policy, or production changes.

- [ ] Improve predictive planning on a task family where small budgets often fail; test a task-conditioned small-tier failure estimate or a materially different action space, calibrate on separate seeds, and compare on held-out seeds.
- [ ] Measure cumulative improvement from prior experience across consecutive real-ledger runs on a new held-out task family. Bind task-family selection, train/validation/holdout splits, seed schedule, baseline, ledger sequence and candidate counts; reject leakage or one-run-only gains.
- [ ] Run and retain ACE failure-recovery drills, including interrupted experiment/finalization and ledger recovery; distinguish process-level tests from host/daemon recovery evidence.
- [ ] Complete the Reverse reuse-boundary comparison as a read-only field mapping for prediction, planning and evidence interfaces. Do not import, call or modify Reverse implementation.
- [ ] Only after cumulative held-out improvement is independently demonstrated, define a read-only export format and mapping to Aether structures with a risk assessment. Production integration requires a separate explicit Owner decision; never change production autonomy from Lab.

## 5. Execution backlog

The actionable backlog is the ordered set of unchecked tasks in Packages L1–L6. Do not create a duplicate shared MR0–MR3 or seven-role checklist here; those common milestones and dependencies are defined in the central Roadmap.

Execution order:
1. Complete L1 whole-agent adapters and paired benchmark evidence.
2. Complete L2 contract and lifecycle verification.
3. Complete L3 receiver-side acceptance and rollback proof.
4. Complete L4 evidence traceability enforcement.
5. Complete L5 fresh bidirectional receipts and qualification evidence.
6. Execute ACE-specific L6 research only within its read-only, no-production-integration boundary; shadow export remains gated by cumulative held-out improvement.

Independent, dependency-free tasks may proceed in parallel; milestone acceptance follows the central Roadmap dependencies.

## 6. Cross-project dependencies

- **Genesis and Reverse:** provide versioned external task, role, routing, lifecycle, transfer and evidence contracts, plus exact-SHA candidate/agent artifacts. Their internal mechanisms remain independent.
- **Aether:** publishes the canonical cross-project Roadmap and shared normative documents.
- **Aether-data:** retains private Lab/ACE ledgers, Arena results and operational artifacts. Lab accesses only documented paths through `ops/store.py`; never copy private contents to this public repository.
- **Evaluation inputs:** every result must bind source SHA, evaluator revision/version, suite version, task identity, budgets and tool policy.

## 7. Acceptance criteria

A Lab package is accepted only when:
- Both platforms are assessed under comparable, reproducible conditions.
- Evaluation reports bind exact source/evaluator/suite revisions and all required evidence digests.
- ECI is emitted only from independently validated calibration data.
- Receiver-side decisions and rollback are independently reproducible.
- Evidence traceability checks detect stale, missing and mismatched records.
- Required unit, integration, contract, end-to-end, negative, failure-injection, regression and security tests pass.
- Exact-SHA Lab CI is green and the result is independently verified.
- No Lab action writes to, promotes or changes either competitor's live repository.

## 8. Risks and blockers

- The 20-category whole-agent suite has no runtime adapters; the evolution exam does not cover anything that needs a model call.
- ECI is unavailable without an independently validated calibration artifact and sufficient samples.
- The public benchmark suite is not a confidential holdout.
- Candidate isolation is a development boundary, not proof of hostile-code containment.
- Fresh accepted rounds and both-direction post-check receipts are outstanding; 72-hour qualification remains false until proven.
- Stage B remains NO-GO under the Genesis-specific trust policy.
- The private store grows towards its 500 MiB ceiling; the plan for the oldest `days/` files is an open Owner decision (Aether-data `AGENTS.md`).
- Lab has no promotion authority and cannot grant execution permissions.

## 9. Evidence and verification

- CI evidence is the newest `Lab CI` run on the exact SHA; it is not copied here. The exam's tests are in `tests/test_siie_behavior.py`.
- Rehearsal of 2026-12-24: exam runs `51654648507` and `51655566645` (helpful, `IMPROVED`), `51655742287` and `51655885716` (harmful, `NOT_IMPROVED`), `51656383259` (second exam refused; such a run was still red then).
- First post-checks, 2026-12-24: `twin_genesis` run `51665653464` passed, but its gain did not repeat clearly (`solving` +0.029, below significance); `twin_revers` run `51666288811` passed and its gain repeated (`choice` +0.053 and +0.061). Undoing a failed post-check is covered by tests, not yet by a live run.
- Keep `qualified_72h=false`: no uninterrupted window has been shown. L1–L5 stay open until their acceptance criteria are met.
- Earlier run-by-run entries are in private `ecooorg/Aether-data/archive/superseded-docs/Aether_Lab/NEXT_2026-12-24.md`. They are history, not instructions.

## 10. Next transition

Proceed with L1: implement the whole-agent runtime adapters and paired benchmark execution for Genesis and Reverse. Preserve the public-suite limitation, require independent ECI calibration, and do not change either platform's execution or promotion authority. L6 ACE shadow export remains blocked until cumulative held-out improvement is demonstrated without leakage.
