# Evolution Memory and Verified Knowledge

**Topic owner:** this document. **Parent:** [Self-Improvement System Specification](SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md).  
**Status:** target knowledge contract; existing stores remain authoritative until a separately tested implementation is approved.

## 1. Purpose

Preserve improvement-cycle experience so future agents avoid repeated failures, reuse successful strategies under the right conditions and understand why a result was accepted or rejected. Memory is a retrieval aid, not authority, current-source substitute or proof.

## 2. Knowledge classes

Every item has exactly one primary class:

| Class | Meaning | Permitted use |
|---|---|---|
| Observation | Directly recorded event/measurement | Context, subject to provenance and scope |
| Hypothesis | Unverified explanation/proposed mechanism | Research input only |
| Verified lesson | Reproducible conclusion supported by accepted evidence | Reuse within applicability limits |
| Rejected lesson | Hypothesis/design failed a valid test or violated a constraint | Avoid repetition; preserve failure conditions |
| Inconclusive record | Insufficient evidence to decide | Identify missing evidence; never count as pass |

Repeated model agreement does not verify a hypothesis.

## 3. Minimum record schema

Record ID/schema version; agent/repository/scope; class and validation state; statement and applicability; source task/experiment IDs; source/parent/candidate revisions and digests; model/provider/role provenance; suite/evaluator identity and version; seeds/configuration/budgets/environment; outcome, delta, uncertainty and regressions; evidence references/digests; counterexamples, limitations and invalidation conditions; creation time/revalidation requirement; superseding/contradictory links. Never store secrets, credentials, public-repository private data or protected holdout contents.

## 4. Validation and transitions

Accept observations only after source/integrity checks. Keep hypotheses unverified until a preregistered test produces a complete result. Verify lessons only with reproducible evidence and required independent evaluation. Rejected lessons require a valid reason; infrastructure error is not proof the hypothesis is false. Inconclusive records remain inconclusive until a new linked experiment supplies evidence. Material changes in code, model, provider, task family, environment or assumptions may invalidate applicability.

Never overwrite history to improve a conclusion. Append a correction or superseding record.

## 5. Retrieval

Expose class/state, source/evidence, date/revision, applicability, counterexamples/limitations and supersession/staleness. Rank by task-family relevance, evidence strength, recency and applicability—not similarity alone. Similar wording does not prove shared conditions. The receiving agent independently checks applicability. Cross-agent transfer remains a hypothesis until verified in the receiving agent.

## 6. Failed work

Preserve original hypothesis/design, failure phase and sanitized diagnostics, cause category (design/implementation/provider/infrastructure/evaluator/policy), attempts consumed, cost/rollback and conditions under which failure might not recur. Provider outage, malformed model output or evaluator failure is not evidence the engineering hypothesis is false. Preserve negative outcomes and terminal states.

## 7. Transfer protocol

Identify source lesson/evidence; source agent/task family/conditions; target agent/task family; architectural differences/adaptation; target baseline/predicted effect; target tests and independent evaluation. The target agent validates independently. Copying code, prompt or memory is not proof of transfer.

## 8. Model weights and training boundary

This document does not authorize fine-tuning, model-weight updates, reinforcement learning against a provider or external training jobs. “Learning” means governed changes to explicit agent-controlled artifacts such as validated skills, search policies, strategy parameters or retrievable knowledge. Each has its own version, evidence and rollback.

## 9. Retention and privacy

Follow repository retention/privacy rules. Preserve records as required by Shared Core and project rules. Never move private dialogue, personal data or secrets into a public repository. Memory must not silently expand what a model or candidate may access.
