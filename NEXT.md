# Aether Lab — NEXT

**Current Lab version:** 0.14.36

## 1. Strategic alignment

- Cross-project milestone sequence: [AETHER_DEVELOPMENT_ROADMAP.md](https://github.com/ecooorg/Aether/blob/main/AETHER_DEVELOPMENT_ROADMAP.md).
- Canonical ecosystem task/status ledger: [AETHER_EXECUTION_REGISTER.json](https://github.com/ecooorg/Aether/blob/main/AETHER_EXECUTION_REGISTER.json). This file owns stable task IDs, cross-project dependencies, accepted statuses and evidence references; this NEXT remains the project-owned execution queue.
- Ownership and traceability contract: [EXECUTION_ARCHITECTURE.md](https://github.com/ecooorg/Aether/blob/main/docs/EXECUTION_ARCHITECTURE.md).
- Lab mission, neutrality, safety and authority boundaries: this repository's `AGENTS.md`.
- Genesis and Reverse are independent competitors pursuing the same self-improvement objective from different architectural foundations. Lab applies comparable external evaluation; it does not prescribe, merge, standardize, select, promote or terminate either mechanism.
- `docs/PLAN.md` is intentionally absent and MUST NOT be recreated. Shared cross-project milestones belong in the central Aether Roadmap; this file contains only Lab's local execution queue.
- Candidate-level evaluation is not whole-agent evaluation. A public benchmark suite is not a hidden or confidential holdout.

## 2. Current state

**Historical implementation snapshot at baseline SHA `5bc0a1aa513d10b3b091a70d404716f9b4e7875d` (not current status evidence):**

- `polygon/agent_capability.py` and `tests/test_agent_capability.py` define the 20-category whole-agent observation/evaluation contract, process/result scoring, Wilson pass-rate intervals, paired same-input/baseline/evaluator/tool-policy/resource-budget comparisons, digest-bound reports and minimum-sample ECI calibration.
- ECI remains unavailable without an independently validated calibration artifact. No Genesis/Reverse whole-agent runtime adapter or end-to-end whole-agent run has been executed.
- `config/agent-capability-suite.json` contains one pinned public task per capability category and SHA-256 prompt digests. It is a public baseline, not a hidden holdout.
- `polygon/evaluate.py` implements end-to-end evaluation of an individual submission with trust-policy refusal, isolated correctness execution, independent reference checking, benchmarking and evidence-ledger output. This is candidate-level evaluation.
- The four-lane target/receipt contract uses only `twin_genesis/` and `twin_revers/`; legacy `arena_target/` and its workflow are retired. Receiver post-check and rollback protocols remain defined but are not yet proven through fresh accepted rounds. `.github/workflows/siie-four-lane-evaluate.yml` performs independent static candidate evaluation; it does not execute candidate code or grant promotion authority.
- `ops/arena/receipt_continuity.py` verifies Genesis and Reverse target manifests, APPLIED chains, private result/patch hashes, evaluator provenance, independent post-check hashes and baseline/result tree digests. It does not by itself establish an accepted round or 72-hour qualification.
- Lab operational ledgers and Arena results are stored in private `ecooorg/Aether-data`; public Lab data remains restricted to documented paths.

## 3. Current development phase

- Complete Lab's independent whole-agent evaluation, cross-platform contract verification and evidence/continuity work.
- Preserve strict neutrality: identical tasks, scoring, budgets and comparable tools; no competitor-specific hidden advantage.
- Continue to treat missing, stale, incomplete or unverifiable evidence as non-passing.
- Preserve Stage B NO-GO and project-specific candidate execution trust policy. Lab does not grant execution or promotion authority.

## 4. Active work packages

### Package L1 — Complete paired whole-agent evaluation and calibrated ECI

**Priority:** P0. **Status:** partial.

- [ ] Implement runtime adapters for both complete agents; candidate-level submissions are insufficient.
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

- Whole-agent runtime adapters and end-to-end paired runs are not yet verified.
- ECI is unavailable without an independently validated calibration artifact and sufficient samples.
- The public benchmark suite is not a confidential holdout.
- Candidate isolation is a development boundary, not proof of hostile-code containment.
- Fresh accepted rounds and both-direction post-check receipts are outstanding; 72-hour qualification remains false until proven.
- Stage B remains NO-GO under the Genesis-specific trust policy.
- Lab has no promotion authority and cannot grant execution permissions.

## 9. Evidence and verification

- Baseline commit: `5bc0a1aa513d10b3b091a70d404716f9b4e7875d`.
- Exact-SHA Lab CI: run `51242180165` passed, including Shared Core integrity, Ruff, operations-script lint, pytest and ACE lint/tests.
- Prior receipt-continuity CI: run `51118372157` passed on SHA `3d9f6b51117412940886b8bc8b4d5375bf749a19`.
- Prior Arena phase-0 run `51117067400` on SHA `9a146e8479d1c9342b3f01c10d046a9862df9946` emitted a GREEN hash-only report with two legacy non-applied Genesis receipts and zero applied receipts. This is not accepted-round or 72-hour qualification evidence.
- The above evidence verifies partial components only; L1–L5 remain open until their full acceptance criteria are met.

### 9.1 Current verification snapshot — 2026-12-23 18:10 UTC

- Current `main` HEAD: `858e09e4c6bb07379a9a32d583e4d599d2e86fd2` (shared-document metadata update). The latest full Lab code/test SHA is `ec030b1a1eb921ca5ac17b4cae633005a9016d77`.
- Exact-SHA Lab CI run `51378747144` passed: **239 main tests** and **284 ACE tests**, plus Ruff, operations lint and Shared Core checks. ACE Conductor run `51378814146` also passed on the same code SHA.
- Subsequent ACE Conductor `51401223952`, ACE Watchdog `51401155038`, Lab watchdog `51402779745` and data archive run `51396061115` passed on the current docs-only HEAD. Lab session `51403229232` was cancelled; do not count it as a successful evaluation session.
- The two previously failing version-sync tests were repaired by aligning `cognitive/ace/versioning.py` and its fixture with the actual `## ACE package version X.Y.Z` heading.
- L1 remains partial: no paired whole-agent runtime adapters/run across all 20 categories and no independently calibrated ECI. L1-05 remains open because stale-calibration and mixed-baseline rejection are not yet demonstrated.
- L2–L5 remain open. The green unit/ACE suites do not establish receiver acceptance, fresh bidirectional post-check receipts or the uninterrupted 72-hour window. Keep `qualified_72h=false`.
- Current Health Check `51405088889` is **red: 9 problems of 29 checks**. Open signals include bidirectional post-check/rollback drill, repository hygiene, stale Lab/ACE session/finalization runs, Lab flow guard, archive freshness and stale `data/lab-ledger` / `data/ace-ledger` branches. The test-suite pass does not resolve these operational/continuity issues.
- Lab remains neutral and read-only with respect to both agents: no candidate execution, write, selection, promotion or production authority is granted.
- The local queue documentation SHA `26e8eab025d9616bc5cb4e6c7c35b8499c2816e9` passed Lab CI run `51404110868`. ACE Conductor run `51405045311` also passed on that SHA. The subsequent queue update triggered Lab CI `51405168896`, which is in progress.
## 10. Next transition

Proceed with L1: implement the whole-agent runtime adapters and paired benchmark execution for Genesis and Reverse. Preserve the public-suite limitation, require independent ECI calibration, and do not change either platform's execution or promotion authority. L6 ACE shadow export remains blocked until cumulative held-out improvement is demonstrated without leakage.
