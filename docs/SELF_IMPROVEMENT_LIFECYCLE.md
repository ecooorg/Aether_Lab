# Self-Improvement Lifecycle

**Topic owner:** this document. **Parent:** [Self-Improvement System Specification](SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md).

## 1. Overview

    INTAKE -> OBSERVE -> DISCOVER -> HYPOTHESIZE -> DESIGN -> CRITIQUE
      -> ISOLATED IMPLEMENTATION -> TECHNICAL VERIFICATION
      -> INDEPENDENT EVALUATION -> CAPABILITY ASSESSMENT
      -> KNOWLEDGE RETENTION -> GOVERNED PROMOTION (optional)

This conceptual contract maps to each repository's native state machine. Do not rename existing workflow states to match it.

## 2. Stage contracts

| Stage | Inputs | Role | Output | Exit condition |
|---|---|---|---|---|
| Intake | Authorized request/queue, scope, constraints | Coordinator | Task ID, repository, authorization basis | Scope authorized |
| Observe | Current code, configuration, workflows, tests, exact-SHA CI/evidence, Aether cross-project roadmap, project-local NEXT queue, prior evidence | Researcher | Reproducible observation and revisions | Facts separated from assumptions; roadmap/queue are planning inputs, not runtime evidence |
| Discover | Observations, gaps, outcomes | Researcher + Architect | Ranked opportunities and evidence gaps | Distinct from existing work |
| Hypothesize | Opportunity and baseline | Architect | Falsifiable claim, metric, mechanism, disconfirming result | Measurable outcome |
| Design | Hypothesis, architecture, constraints | Architect | Bounded design, alternatives, dependencies, risks, rollback, acceptance | Within current authority |
| Critique | Design and source context | Critic | Findings, severity, disposition | No unresolved critical finding |
| Isolated implementation | Approved design, pinned parent, path/budget limits | Engineer | Candidate, tests, provenance | Isolated and digest-pinned |
| Technical verification | Candidate and deterministic checks | Engineer + trusted CI | Exact-revision test/static/security results | Required checks pass |
| Independent evaluation | Candidate, baseline, suite, policy | Evaluator | Comparison report | Pass, no protected-floor violation |
| Capability assessment | Baseline/candidate agent reports | Evaluator | Per-capability deltas, uncertainty, regressions | Preregistered gain supported |
| Knowledge retention | Lifecycle and evidence | Coordinator/store | Immutable outcome and lessons | Provenance validates |
| Governed promotion | Dossier and existing authorization | Existing trusted gate/operator | Decision and rollback reference | All repository gates pass |

## 3. Hypothesis record

Record stable task/experiment ID; observed problem/source; baseline identity/value or explicitly not measured; expected mechanism; target metric and meaningful effect; protected metrics/regression limits; suite/evaluator/config/seeds/budgets; disconfirming outcome; dependencies, risks and rollback. If no baseline exists, measure first.

## 4. Conceptual states

**PROPOSED -> TRIAGED -> DESIGNED -> CRITIQUE_PASSED -> IMPLEMENTED -> TECHNICALLY_VERIFIED -> INDEPENDENTLY_EVALUATED -> CAPABILITY_ASSESSED -> RETAINED**

At any stage a record may become **REJECTED**, **INCONCLUSIVE** or **BLOCKED**. **PROMOTION_ELIGIBLE** is a dossier condition, not an action. **PROMOTED** is recorded only after the existing trusted mechanism confirms the exact revision. A transition requires its artifact. Skip a stage only if a repository-specific specification explicitly permits it.

## 5. Failure and retries

Missing authorization, unknown policy, digest mismatch, missing evaluator, invalid output or uncertain isolation: fail closed. Technical failure: preserve diagnostics and fix within existing attempt budget. Provider error: record provider/model/sanitized error/attempt; never pass. Evaluator error, timeout or incomplete suite: **INCONCLUSIVE**. Protected-floor regression: **REJECTED** unless existing policy defines a separately authorized exception. Retry ceilings belong to existing contracts; never reset or evade them. Independent tasks may continue.

## 6. Evidence manifest

Retain task/hypothesis IDs; exact repository/revision; parent/candidate digests; model/provider/role provenance; prompt/tool policy versions; tests, suite and evaluator versions; seeds, budgets, environment/configuration; all outcomes/retries; Critic/evaluation/capability reports; rollback; knowledge references. The manifest must let an independent reviewer determine what ran and reproduce it where possible.

## 7. Strategic injections and repository gates

A Strategic Evolution Injection enters at Intake. Its schema, target selection and bounded processing remain owned by STRATEGIC_EVOLUTION_INJECTIONS.md; it does not bypass stages. Genesis and Reverse process it independently. Generated patches remain inert unless a separate gate authorizes execution. This lifecycle never overrides Genesis P0–P6/Stage A/Stage B/Aether_Lab gates or Reverse GROUND/TRACE/A2/test-evolution/protected-path/release controls.

## 8. Canonical outcome classification

The shared runtime classifier normalizes, but does not replace, repository-native states:

- **PASSED** only when evaluation is complete, authorization is present, candidate identity is explicitly matched, and no failure records exist.
- **REJECTED** only for an explicit candidate-negative result or a nominal success that carries failure records.
- **BLOCKED** for missing authorization, identity mismatch, refusal, disabled execution, malformed controls or unknown status.
- **INCONCLUSIVE** for incomplete work, timeout, unavailable evaluator and generic execution/evaluator failure. A generic failed status is not enough to infer a candidate defect.

The classifier is advisory evidence normalization only. It grants no execution or promotion authority. Each repository must bind the identity-match input to its own trusted candidate/evidence verification before treating a result as passed.


## 9. Completion

A cycle is complete only with valid artifacts and an outcome retained with supported improvement, rejected with reason, inconclusive with missing evidence, or blocked with unmet prerequisite. Proposal generation, compilation, green intake CI or model self-report is not completion.
