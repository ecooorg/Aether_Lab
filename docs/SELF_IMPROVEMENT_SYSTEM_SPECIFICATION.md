# Self-Improvement System Specification

**Class:** normative target architecture. **Applies to:** Aether Genesis and Aether Reverse.  
**Place:** general rules for the original agents and for work by outside models. For the united agent Aether the documents of the [current program](https://github.com/ecooorg/Aether/blob/main/docs/INDEX.md) are more exact and count first (Owner decision, 2026-12-26).  
**Implementation status:** this specification does not assert that every described component is implemented or enabled.

## 1. Purpose

Define one unambiguous architecture connecting model selection, specialist roles, research, engineering, independent evaluation, capability measurement, durable learning and governed promotion. The objective is measurable, reproducible and safe capability growth—not maximum code churn or autonomous activity.

The research subject is motivation and initiative inside the agents, and self-improvement is the means to test and develop them (Owner decision, 2026-12-24): agents originate questions, ideas and goals, external models may implement them, and independent evaluation decides what they are worth. Agents are objects of research, not competitors of external models. Contributions of external models and assistants MUST be attributed separately from the agent's own. Claims are limited to functional signs and MUST NOT assert subjective consciousness.

## 2. Normative language and precedence

**MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT** and **MAY** are requirements keywords.

Precedence: Owner's current-session instruction (subject to non-waivable security limits) → Shared Core and project AGENTS.md → existing security, privacy, authorization, release, stage and launch-gate specifications → Aether's AETHER_DEVELOPMENT_ROADMAP.md for cross-project milestone sequence and the project's root NEXT.md for local task order → specialized technical contracts. Current implementation/runtime status MUST be derived from current code, configuration, workflows, tests and exact-SHA execution evidence; neither roadmap nor task queue is runtime evidence. No project-local roadmap, capability ledger, status register or secondary task list is permitted. This specification owns the conceptual architecture only. Each specialized document owns its detailed topic. If requirements conflict, follow the higher-precedence source and fail closed for the affected operation. A proposal, model output, green workflow or example never grants permission.

## 3. Definitions

- **Agent:** complete Aether system, including trusted orchestration, tools, memory, policies and model calls.
- **Model:** replaceable inference engine; not the agent itself.
- **Role:** logical responsibility with defined inputs, outputs and permissions; not necessarily a separate process.
- **Candidate:** isolated, content-identified proposed code or policy change.
- **Hypothesis:** falsifiable claim about expected improvement; not evidence.
- **Evidence:** provenance-bound observation from an identified test, evaluator or experiment.
- **Capability:** demonstrated ability of the agent-level system on a defined task class under pinned configuration.
- **Verified knowledge:** reusable lesson supported by reproducible evidence and applicability limits.
- **Promotion:** governed transition into a more trusted operating context.

## 4. Two improvement tracks

### Code Evolution
Changes software: algorithms, architecture, orchestration, tools, data structures, tests or runtime behavior. Each candidate MUST be tied to an exact parent revision and digest, stay within authorized isolation and paths, preserve security policy, pass applicable tests and exact-revision CI, retain provenance/regressions/cost/rollback evidence, and enter trusted runtime only through the existing promotion/release gate.

### Learning Evolution
Improves how an agent discovers, evaluates, stores and reuses knowledge: validated declarative skills, retrieval policies, research strategies, task-selection heuristics and experiment design.

Learning Evolution MUST NOT be interpreted as permission to change model weights, treat self-reports as verified knowledge, execute generated code as trusted policy, change access control/evaluator policy, or bypass evidence/security/promotion gates. Learning artifacts are versioned and validated. A memory entry is not automatically a learned capability.

## 5. Target architecture

    OBSERVE -> DISCOVER -> FALSIFIABLE HYPOTHESIS -> DESIGN
      -> INDEPENDENT CRITIQUE -> ISOLATED ENGINEERING
      -> TECHNICAL VERIFICATION -> INDEPENDENT EVALUATION
      -> CAPABILITY ASSESSMENT -> KNOWLEDGE RETENTION
      -> GOVERNED PROMOTION (optional)

Specialized contracts:
- [Model orchestration](AI_MODEL_ORCHESTRATION.md)
- [Agent roles](AI_AGENT_ROLES_AND_RESPONSIBILITIES.md)
- [Lifecycle](SELF_IMPROVEMENT_LIFECYCLE.md)
- [Capability evaluation](CAPABILITY_EVALUATION.md)
- [Evolution memory](EVOLUTION_MEMORY_AND_KNOWLEDGE.md)
- [Documentation compliance](DOCUMENTATION_COMPLIANCE.md)
- [Requirements registry](SELF_IMPROVEMENT_REQUIREMENTS.json)

## 6. Separation and evaluation

Logical roles are Strategic Architect, Researcher, Engineer, Critic, Evaluator, Coordinator and Routine Worker. The proposer MUST NOT be the sole evaluator; the implementer MUST NOT be the sole approver. LLM critique is useful review input, not a substitute for deterministic tests, trusted evaluation or independently operated evaluation where required. Model diversity and majority agreement do not establish correctness.

A green CI run proves only that its checks passed for the exact revision. Distinguish technical correctness, security/authorization, independent candidate evaluation, agent capability benchmarks, and release/promotion authorization. Missing, malformed, incomplete, timed-out or evaluator-error results are never passes.

## 7. Model selection

Route by demonstrated task competence, not hard-coded brand ranking. MR0–MR3 describe task requirements, not permanent model rankings. Eligibility requires current evidence for exact provider/model, task family, output contract, context, tools and safety constraints. Fallback MUST preserve the required level; otherwise block the task and continue independent work. This specification does not connect providers or grant credentials.

## 8. Genesis and Reverse independence

This section concerns the frozen originals of both agents. Their new halves, `champion/` and `challenger/`, are parts of one agent.

The agents share vocabulary and evidence principles but MUST retain independent architectures, execution state, model adapters, queues, implementation choices and release decisions. A shared proposal/task ID does not imply shared state. One agent's implementation, benchmark or approval is not proof for the other. Cross-agent transfer requires target-specific adaptation and evaluation.

## 9. Immutable safety envelope

No evolving agent or model role may grant itself repository/deployment/release permissions, credential access, execution classes, network access, evaluator/holdout access, trust roots, signing keys, launch thresholds, reviewer requirements or Owner-only decisions. Such changes require separate governance. If a boundary is unclear, block the action.

## 10. Implementation status discipline

Label mechanisms **implemented and verified**, **implemented, not accepted**, **planned**, **experimental/shadow** or **blocked**. Never describe planned/experimental behavior as operational. Documentation alone does not complete a task. Current implementation/runtime status MUST be established from code, configuration, workflows, tests and exact-SHA execution evidence. A project-local root NEXT.md records actionable task order and task state, not runtime truth; AETHER_DEVELOPMENT_ROADMAP.md records cross-project milestones, not project-local task completion. The shared SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md is the sole cross-project requirement-level status summary and MUST bind its snapshot to exact repository SHAs and observed verification runs. It is not a project-local capability ledger, runtime-status source or task queue. No project-local secondary capability/status ledger is maintained; implementation truth is established exclusively from current source, configuration, workflows, tests and exact-SHA evidence.

## 11. Adoption sequence

Publish and cross-link docs; validate links/registry/terminology; map each target mechanism to code/tests/workflows/status; record cross-project milestone changes in AETHER_DEVELOPMENT_ROADMAP.md and project-local actionable tasks in the relevant NEXT.md; implement model profiles/routing as a separately scoped change; add capability benchmarks and memory validation; introduce new orchestration in read-only/shadow mode; consider promotion only after exact-revision evidence and existing independent gates pass. This documentation task does not authorize implementation of later steps.

## 12. Successful cycle

A cycle is successful only when problem and falsifiable hypothesis are recorded; candidate and baseline are reproducibly identified; technical and security checks pass; the independent evaluator passes; capability measurements support preregistered improvement without protected-floor regressions; evidence/lessons are retained; and promotion, if any, uses the existing authorized gate. Otherwise report incomplete, inconclusive, rejected or blocked.

## 13. Project-specific status ownership

This shared conceptual specification intentionally contains no repository-specific implementation inventory, runtime status, task list or project progress snapshot. Such information is not normative here and must not be copied into another document. Determine actual implementation status from the owning repository's current code, configuration, workflows, tests and exact-SHA CI evidence. Use the root `NEXT.md` only to discover the owning project's actionable work queue.
