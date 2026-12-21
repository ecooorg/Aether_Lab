# AI Agent Roles and Responsibilities

**Topic owner:** this document. **Parent:** [Self-Improvement System Specification](SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md).  
**Status:** normative responsibility model. Roles may be prompts, jobs or services, but authority boundaries remain distinct.

## 1. Role contract

A role is a logical responsibility, not an identity or permission grant. Each handoff identifies role, task, inputs, expected artifact, limits and acceptance criteria.

| Role | Responsibility | Required output | May approve own output? |
|---|---|---|---|
| Strategic Architect | System direction and architecture | Decision, constraints, alternatives, dependencies, measurable criteria | No |
| Researcher | Evidence, prior art, bottlenecks, opportunities | Source-backed brief, confidence, evidence gaps | No |
| Engineer | Bounded implementation | Candidate diff/artifact, tests, provenance | No |
| Critic | Adversarial review | Findings, severity, counterexamples, corrections | No |
| Evaluator | Measurement against pinned baseline/policy | Traceable evaluation report and verdict | No; no deployment authority |
| Coordinator | Classification, routing, sequencing, records | Task state, route, handoff, evidence manifest | No |
| Routine Worker | Narrow deterministic/low-risk work | Schema-valid result and deterministic evidence | No |

## 2. Strategic Architect

MUST inspect relevant architecture, roadmap, implementation and evidence. Distinguish observation from hypothesis; record alternatives, trade-offs, dependencies, failure modes and falsifiable criteria. MUST NOT self-approve or change security policy, credentials, evaluator policy or release gates.

## 3. Researcher

MUST use traceable sources and record revision/date. Distinguish primary evidence, interpretation and inference; identify contradictions and unknowns. Research is proposal input, not verified knowledge. Do not expose secrets, protected holdouts or private data outside approved boundaries.

## 4. Engineer

Work only within approved repository, paths, isolation and attempt budget. Preserve exact parent/candidate identity, add tests and provide reproducible change summary. Do not change acceptance criteria after observing results, weaken checks, modify protected evaluator assets or claim capability gain from compilation.

## 5. Critic

Review independently from implementer's reasoning path. Challenge whether problem is evidenced, hypothesis falsifiable, design minimal, dependencies/risks/regressions covered, tests adequate, baseline comparable and claims supported. Critic pass is not test pass, evaluator verdict or promotion authorization. Use a distinct model/provider or separately operated reviewer when policy requires it; record identity and conflicts.

## 6. Evaluator

Apply pinned trusted contract; bind report to exact candidate, baseline, suite, evaluator version, configuration, seeds and budgets. LLM self-report is not evaluator evidence. Return explicit passed, failed, inconclusive, timed-out or evaluator-error. Evaluator does not grant release/deployment permission.

## 7. Coordinator

Own routing and lifecycle bookkeeping, not result truth. Enforce task level, provider/data/tool/budget constraints, attempt counters, required roles/gates, valid transitions and provenance. Never waive a gate, downgrade a task to obtain a pass or turn evaluator error into success.

## 8. Routine Worker

Handle narrow work with fully specified acceptance. Do not reinterpret strategic scope or perform unreviewed redesign. Escalate ambiguity, security concerns or work beyond assigned level.

## 9. Separation and independence

Proposer is never sole evaluator; implementer is never sole Critic/evaluator. A separate model call is not automatically independent if it shares hidden context, data, code or decision authority. Evaluator uses pinned executable or independently controlled method appropriate to claim. No role approves its own permissions, trust policy, exception or promotion.

## 10. Handoff record and Owner authority

Record task ID/state, source revision/input digests, sender/receiver roles, requested action/non-goals, model requirements/budget, output schema/acceptance, prior findings/disagreements and evidence references. Owner authority remains unchanged; no role infers approval from silence, old messages, recommendations or successful tests. Autonomous operation stays within standing scope and immutable safety envelope.
