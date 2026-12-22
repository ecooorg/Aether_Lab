# Aether Lab — NEXT

Owner-plan checklist for the neutral evaluation and evidence repository. `docs/PLAN.md` is intentionally absent and MUST NOT be recreated. This checklist does not replace the existing evaluator contracts in `docs/ARENA.md`, `docs/CONTINUITY.md`, `docs/RESEARCH_PROTOCOL.md`, the shared requirements registry or traceability matrix. Lab remains neutral and has no agent-promotion authority.

## Owner plan execution checklist — prompt_aether.docx

Source: complete 20-page Owner plan supplied in this conversation. `[x]` means the stated artifact/behavior was directly verified in this repository; `[ ]` means open, partial, externally blocked or not yet verified. A checkbox is not a substitute for code, passing tests, exact-SHA CI and evidence.

### 0. Preparation
- [x] Read this repository's complete `AGENTS.md`.
- [ ] Complete source/configuration/test/workflow/CI audit and record exact baseline SHA.
- [ ] Complete four-repository integration map and verify versions, dependencies and CI.

### 1. Common interfaces and model routing
- [x] Shared target architecture and model-orchestration contract are present in the synchronized documentation set.
- [ ] MR0 executable, provenance-backed model registry with capability, modality, tool, context, measured quality/latency/cost/reliability, limits, availability, freshness and config-version fields.
- [ ] MR1 measured capability routing for architecture, research, code analysis/generation/refactoring, critique, testing, evidence evaluation, coordination and ambiguous tasks.
- [ ] MR2 configurable quality/cost/latency/reliability/complexity/history/evidence optimization with auditable decisions.
- [ ] MR3 fail-closed fallback, minimum capability floor, explicit refusal and complete switch/rejection audit.
- [ ] No-silent-downgrade tests for missing provider/model, budget, capability, latency, quality, fallback failure, policy conflict and unverifiable tier.
- [ ] Both agents use compatible routing contracts; Lab independently verifies routing.

### 2. Seven executable roles
- [x] Shared role definitions and target contracts are documented.
- [ ] Strategic Architect executable role.
- [ ] Researcher executable role with source-backed findings, hypotheses, confidence and uncertainties.
- [ ] Engineer executable role with implementation, tests, integration and exact SHA evidence.
- [ ] Independent Critic with blocker authority, threat/regression analysis and evidence-based objections.
- [ ] Evaluator with independent test execution, metrics, baselines, limitations and acceptance decisions.
- [ ] Coordinator with dependency/lifecycle/task-ledger/handoff/completion controls; cannot self-certify.
- [ ] Least-privilege Routine Worker without architecture/security/promotion authority.
- [ ] Implement all seven roles in Genesis.
- [ ] Implement all seven roles in Reverse.
- [ ] Each role has 15 contract fields: ID, version, purpose, input/output schemas, authority, MR routing, context/memory, handoff, errors, timeouts, retries, audit events, unit and integration tests.
- [ ] Prove role-specific interfaces, permissions and results; no seven-prompt/one-model substitution.

### 3. Lifecycle and handoffs
- [ ] Real Coordinator → Researcher → Strategic Architect → Critic → Engineer → Evaluator → Critic → Coordinator execution.
- [ ] Routine Worker integrated only into bounded repeatable steps.
- [ ] Critic/Evaluator rejection returns work to the appropriate prior stage.
- [ ] Every handoff binds task ID, roles, input/output digests, model/version, timestamp, result, validation status and evidence.
- [ ] Receiver verifies each handoff; sender assertions alone are untrusted.

### 4. Whole-agent evaluation (Lab)
- [ ] Evaluate complete Genesis and Reverse agents, not just candidates/functions.
- [ ] Cover 20 capabilities: architecture, research, hypotheses, planning, code generation, debugging, refactoring, critique, self-error detection, independent verification, tools, routing, reliability, security, evidence, memory, collaboration, recovery, cost and stability.
- [ ] Reproducible benchmarks include ID/category/difficulty/version/input/correctness/scoring/controls/negative cases/baseline/expected outcomes.
- [ ] Score process and result; implement calibrated, configurable Evolution Capability Index.
- [ ] Publish category/overall scores, sample size, baseline, methodology/date, applicable confidence intervals and limitations.
- [ ] Compare agents on identical tasks, inputs, criteria, budgets and comparable tools.
- [ ] Preserve Lab neutrality and no-promotion authority.

### 5. Receiver-side revalidation
- [ ] Receiver independently validates patches, knowledge, hypotheses, artifacts and research results.
- [ ] Validate integrity, provenance, source, version, compatibility, schema, dependencies, semantics, knowledge conflicts, security, reproducibility, applicability and integrated outcome.
- [ ] Complete contract: transfer/sender/receiver IDs, source repo/SHA/artifact digest, schema, target baseline/environment, procedure/results, decision, rollback, timestamp and evidence.
- [ ] Persist ACCEPTED, ACCEPTED_WITH_LIMITATIONS, REJECTED, NEEDS_REVIEW and ROLLED_BACK.
- [ ] Fail closed on validation failure; critical transfers use an independent evaluator.
- [ ] Test corrupt digest, stale baseline, source substitution, incompatible schema, malicious/invalid artifact, false claim, knowledge conflict, failed tests, success and rollback.

### 6. Evidence traceability
- [x] Shared requirements registry and traceability-matrix documents are present.
- [ ] Implement Requirement → Design → Implementation → Test → CI → exact SHA → Artifact → Independent Validation → Final Status.
- [ ] Evidence records bind evidence/requirement/component IDs, repo, SHA, path, artifact digest, test/CI IDs, model, role, timestamp, result, provenance and validation.
- [ ] Implement SHA-256, chain/tamper verification, artifact-reference checks, missing/stale evidence detection and exact-SHA binding.
- [ ] DONE is impossible without code, passing tests, exact-SHA CI and independent evidence.
- [ ] Lab detects incomplete, stale, mismatched and fabricated evidence.

### 7. Cross-repository integration
- [ ] Compatible task, role, routing, evidence, transfer, provenance and evaluation-result contracts across Genesis and Reverse.
- [ ] Lab independently evaluates agents, routing, roles, transfers and evidence and reports discrepancies.
- [ ] One versioned shared contract; no duplicate protocol implementations.
- [ ] Preserve independent Genesis/Reverse architectures and evolution engines.
- [ ] Keep private Aether-data contents private; never copy them to public repositories.

### 8. Verification
- [ ] Unit, integration, contract, end-to-end, negative, failure-injection, regression and security tests for each component.
- [ ] Verify normal/invalid input, missing provider, network error, timeout, partial failure, redelivery, duplication, version conflict, corruption, rollback, Lab outage and missing evidence.
- [ ] Real interfaces are exercised in integration tests; mocks are not sole proof.

### 9. Safety
- [ ] Production self-evolution remains disabled.
- [ ] Test-evolution remains disabled absent separate authorization.
- [ ] No automatic candidate promotion to live `main`.
- [ ] Preserve secrets/permissions, security gates, fail-closed behavior, retention limits and private-data boundaries.
- [ ] New mechanisms remain in authorized isolated/shadow mode; no authority inferred from implementation.

### 10. Ordered project phases
- [ ] 1. Full four-repository audit.
- [ ] 2. Formalize common interfaces.
- [ ] 3. Implement MR0–MR3.
- [ ] 4. Implement seven Genesis roles.
- [ ] 5. Implement seven Reverse roles.
- [ ] 6. Integrate real handoffs.
- [ ] 7. Implement whole-agent evaluation in Lab.
- [ ] 8. Implement receiver-side validation.
- [ ] 9. Implement evidence traceability.
- [ ] 10. Integrate all components.
- [ ] 11. Unit and contract tests.
- [ ] 12. Integration and end-to-end tests.
- [ ] 13. Failure-injection tests.
- [ ] 14. Full CI.
- [ ] 15. Fix all failures without weakening gates.
- [ ] 16. Rerun full CI after final changes.
- [ ] 17. Independent verification.
- [ ] 18. Update documentation and traceability matrix.

### 11. Final acceptance
- [ ] MR0–MR3 implemented, integrated into both agents and independently checked by Lab; no-silent-downgrade proven.
- [ ] Seven roles run in both agents with distinct runtime contracts and real handoffs.
- [ ] Critic/Evaluator block bad work; Coordinator governs lifecycle; Routine Worker is least-privileged.
- [ ] Lab publishes reproducible whole-agent benchmark, calibrated ECI, baseline and limitations.
- [ ] Receiver validation, persisted decisions, fail-closed integration and rollback are proven.
- [ ] Every requirement has code, passing tests, exact-SHA CI, digest-bound evidence and independent validation.
- [ ] Final report includes changed files, architecture, roles/routing/transfers, evaluation and receiver reports, traceability, tests, CI IDs, SHAs, limitations and remaining work.

**Completion rule:** a document, interface, added test, queued workflow or copied checkbox is not completion. Require working implementation, passing exact-SHA checks and linked evidence.

## Lab-specific execution notes

**Verified partial implementation:** `polygon/agent_capability.py` and `tests/test_agent_capability.py` define the 20-category whole-agent observation/evaluation contract, process/result scoring, Wilson pass-rate intervals, paired same-input/baseline/evaluator/tool-policy/resource-budget comparisons, digest-bound reports and minimum-sample ECI calibration. ECI remains unavailable without an independently validated calibration artifact. No Genesis/Reverse agent runtime adapter or end-to-end whole-agent run has yet been executed; the owner-plan acceptance checkboxes remain open.

- [x] `polygon/evaluate.py` implements end-to-end evaluation of an individual submission with trust-policy refusal, isolated correctness execution, independent reference checking, benchmarking and evidence-ledger output.
- [x] Cross-arena target/receipt contract is documented around `arena_target/`; receiver post-check and rollback protocol is defined.
- [x] Lab operational ledgers and Arena results are designated for private `ecooorg/Aether-data`, not public repository storage.
- [ ] Implement whole-agent evaluation of Genesis and Reverse across all 20 capabilities; candidate-level evaluation is not whole-agent evaluation.
- [ ] Implement reproducible paired whole-agent benchmarks, calibrated ECI, baselines, sample-size/confidence reporting and limitations.
- [ ] Independently validate MR0–MR3 decisions, role contracts, real handoffs, receiver validation and evidence completeness.
- [ ] Complete fresh exact-SHA verification for both Arena directions and the uninterrupted 72-hour GREEN qualification; do not infer qualification from aligned paths or a successful component workflow.
- [ ] Preserve Stage B NO-GO and project-specific candidate execution trust policy.
- [ ] Complete `python -m pytest -q` and `ruff check .` and required CI on the final SHA.

**Current verified baseline:** `main` was `fcd478b3581253d59282a42a3397584d78ec3fdf` before this NEXT.md addition.

## Cross-agent receipt continuity
- [x] `ops/arena/receipt_continuity.py` verifies Reverse and Genesis target manifests, APPLIED chains, private result/patch hashes, evaluator provenance, independent post-check hashes and baseline/result tree digests. `.github/workflows/arena.yml` runs the verifier before evaluation and retains only a hash-only report. Lab CI run `51118372157` passed on SHA `3d9f6b51117412940886b8bc8b4d5375bf749a19`; Arena phase-0 run `51117067400` on SHA `9a146e8479d1c9342b3f01c10d046a9862df9946` emitted a green report (two legacy non-applied Genesis receipts; zero applied receipts). Package 2 still requires a fresh accepted round and both-direction post-check evidence.


## Whole-agent public benchmark suite — partial

Added `config/agent-capability-suite.json` with one pinned public task for each of the 20 capability categories and SHA-256 prompt digests. `load_benchmark_suite` validates schema, category coverage, unique IDs and prompt integrity. This is a public baseline, not a hidden holdout; no live Genesis/Reverse agent execution, ECI calibration or promotion is authorized.
