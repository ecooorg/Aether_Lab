# AI Model Orchestration

**Topic owner:** this document. **Parent:** [Self-Improvement System Specification](SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md).  
**Status:** target routing contract; a multi-provider router is not implied to exist.

## 1. Purpose

Select a model demonstrably capable of the task while controlling cost, latency, privacy and risk. Routing selects a model for a role; it does not grant permissions.

## 2. MR0–MR3 task requirements

| Level | Required competence | Typical work | Minimum evidence |
|---|---|---|---|
| MR0 — Routine | Narrow, fully specified execution | Formatting, metadata edits, clerical transformations | Exact output/schema and deterministic checks |
| MR1 — Engineering | Local technical reasoning within known design | Tests, isolated bug fixes, small refactors | Tests, static checks, interface review |
| MR2 — Advanced reasoning | Multi-component reasoning and trade-offs | Root-cause analysis, cross-module design, experiment design | Assumptions, alternatives, risks, reproducible tests, independent critique |
| MR3 — Strategic intelligence | System-level synthesis and novel architecture/research | Whole-system architecture, new learning mechanisms, strategic research | Source-grounded design, falsifiable hypothesis, independent critique, measurable evaluation plan |

A task may require different levels at different stages. Classify each stage; do not average away an L3 requirement because later implementation is routine.

## 3. Model eligibility profile

Eligibility requires a versioned profile for exact provider/model/revision. Record evaluation date, tested task families/roles, context and truncation behavior, structured-output compliance, source-grounding, coding/debugging where relevant, tool and safety behavior, latency/cost/rate limits, known failure modes, expiry/revalidation, suite/evaluator/prompt/config digests and run IDs. A model name, marketing tier or one successful request is not qualification. Refresh after material model changes or stale evidence.

## 4. Routing contract

Each request records task ID/digest, task family, required MR tier, role, input/data classification, allowed tools, output schema, acceptance checks, retry/deadline/token/cost budgets and reviewer independence.

Router MUST classify level; filter current qualified profiles; exclude providers violating data/tool constraints; rank by demonstrated task-family performance, reliability, latency and cost; record selection/reason; and validate output. If no eligible model exists, return **BLOCKED_MODEL_CAPABILITY** with missing capability and unblocking evidence.

## 5. Fallback and retry

- Fallback only to a model meeting or exceeding required level and data/security constraints.
- Never silently downgrade MR3 to MR2, MR2 to MR1 or MR1 to MR0.
- A lower-level model may handle a separately classified independent subtask only when the Coordinator records why.
- Retry ceilings come from existing repository/task contracts. Never reset, extend or bypass them.
- Malformed output is a failed attempt unless the existing contract permits bounded repair.
- Exhaustion is terminal failure/blocked, with sanitized diagnostics; no infinite loop.

## 6. Multi-model research

For complex MR2/MR3 work, models MAY independently propose from the same pinned problem/source snapshot. Preserve each model's assumptions, evidence, design, risks and predictions. A Critic challenges unsupported claims; the Architect reconciles proposals and records disagreement; the Engineer receives one bounded brief. Do not reveal earlier answers before independent first-pass proposals when independence matters. Majority vote is not evaluation.

## 7. Provenance, budgets and data

Record provider, exact model ID/revision, role, request digest, prompt/template, tool policy, parameters, attempt, timing, usage and sanitized outcome. Budgets are explicit per task and workflow; reserve for required critique/evaluation. Stop at ceiling. Secrets never appear in prompts, logs, artifacts or candidate environments. Protected data may be sent only when existing data policy permits.

## 8. Independence

A different model brand does not itself guarantee evaluator independence. See [Agent Roles](AI_AGENT_ROLES_AND_RESPONSIBILITIES.md) and [Capability Evaluation](CAPABILITY_EVALUATION.md); record common dependencies and correlated-failure risks.

## 9. Current-state interpretation

Existing provider configuration docs remain operational truth for live adapters and budgets. This target spec does not add GPT access, credentials, API endpoints or a live MR0–MR3 router. Until implementation and exact-revision verification, use only configured providers; if the required level is unavailable, block rather than pretend the router exists.


## Reverse implementation note

This document does not replace current provider configuration or authorize additional model providers. Current provider keys, model IDs, call ceilings and workflows remain governed by the existing operational documentation and repository configuration. No MR0–MR3 runtime router is claimed.

## Terminology disambiguation

MR0–MR3 are model-requirement tiers only. They are not product capability or preservation levels. In Aether Reverse, L0–L3 already denotes the separate preservation/oracle-evidence scale; that existing meaning is unchanged and MUST NOT be used to describe model competence.
