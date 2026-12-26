# Strategic Evolution Injections

Retired on 2026-12-26 with the twin copies it fed. Nothing here is current; the current programme is the
[agent development strategy](https://github.com/ecooorg/Aether/blob/main/docs/AGENT_DEVELOPMENT_STRATEGY.md).

## Purpose

Strategic Evolution Injections are manually requested batches of high-leverage engineering tasks prepared by a capable external assistant or model. They complement—not replace—the autonomous discovery and mutation processes in Aether_Reverse and Aether_Genesis.

The objective is to widen the search beyond small mutations by periodically supplying well-researched, technically specific opportunities with credible implementation designs. A proposal is a hypothesis, never evidence of improvement and never permission to bypass an agent's architecture, evaluator, security gates, or owner authorization.

This protocol is manual. There is no schedule, recurring job, automatic model call, or fixed time interval. The Owner initiates each batch by asking a capable assistant to prepare a new strategic injection package.

## Assistant trigger and default output

When the Owner asks for a new strategic injection batch, follow this document in full. Unless the Owner specifies another size, prepare **one package containing 100 distinct injections**.

The assistant must not fill the quota with shallow paraphrases. If 100 genuinely distinct, evidence-grounded proposals cannot be produced, report the number that meet the quality bar and explain the shortfall; do not pad the package.

A batch may be prepared by one strong assistant or by several independent strong models. If several models contribute, preserve per-proposal authorship/model provenance where available, then deduplicate and critically review the combined set. The model that proposes an item is not its evaluator.

## Required research before drafting

1. Read this protocol and the relevant instructions in the target repository's `AGENTS.md`.
2. Inspect the current architecture, roadmap, capability/status documents, safety and evaluation contracts, and relevant implementation/tests in both agents.
3. Review recent cross-evolution and self-evolution evidence available in Aether_Lab, including rejected candidates, failure reasons, baselines, accepted changes, regressions, and open limitations. Use the latest verifiable state, not stale summaries.
4. Identify bottlenecks that explain low-value or repetitive mutations. Distinguish a measured problem from a hypothesis.
5. Consider opportunities at multiple levels: algorithms, representations, memory and retrieval, planning, search, evaluation, causal diagnosis, experiment design, robustness, observability, resource efficiency, and entirely new capabilities.
6. Do not expose, copy, or embed secrets, credentials, private user data, or protected/hidden evaluation material in a public repository or package. Refer to protected evidence by safe identifiers and aggregate findings only.

If current evidence or source access is unavailable, mark the affected claims as unverified and do not invent findings.

## What counts as one injection

Each injection must be a concrete, independently trackable engineering task—not a vague aspiration, feature slogan, generic prompt, or bare code patch. Each record must contain:

- `id`: stable batch-local identifier, e.g. `SI-001`.
- `title`: concise and specific.
- `target`: Reverse, Genesis, Lab-supporting, or separately described target-specific variants.
- `problem_statement`: the observed limitation and its impact.
- `evidence`: file paths, test names, run IDs, metrics, or explicitly labelled inference; distinguish verified facts from hypotheses.
- `hypothesis`: why the proposed change should improve a measurable outcome.
- `primary_design`: a technically detailed preferred solution, including relevant components/interfaces and data flow.
- `alternatives`: at least one credible alternative and why the primary design is preferred; include a materially different approach when appropriate.
- `implementation_steps`: bounded, ordered steps that an agent can execute.
- `acceptance_criteria`: measurable success criteria, baseline comparison, regression floors, and explicit rejection conditions.
- `tests_and_experiments`: unit, integration, adversarial, ablation, or benchmark scenarios needed to establish the claim.
- `risks_and_constraints`: compatibility, security, resource, data, and architecture risks.
- `rollback`: how to revert safely and verify restoration.
- `dependencies`: prerequisites and blocking decisions.
- `novelty_and_overlap`: why this is distinct from other items and existing work.
- `provenance`: preparing assistant/model, preparation date, source revisions inspected, and any uncertainty.

A strong item states what to build, where it belongs, why it is likely to help, how to test it, and what result would disprove the hypothesis.

## Diversity and quality control for a 100-item package

- Make the 100 items meaningfully distinct. Group them into coherent themes, but do not count substeps, parameter variants, or renamed versions as separate injections.
- Cover both incremental improvements and ambitious capability expansions. Include foundational work where it unlocks several later improvements.
- Do not assume every idea should be implemented in both agents. Respect their independent architectures and evolutionary strategies.
- Where a concept is relevant to both agents, provide separate Reverse and Genesis designs or explain the different adaptation paths. Never prescribe a shared internal evolution mechanism.
- Prefer high expected value, testability, feasibility, and strategic leverage over novelty for its own sake.
- Identify dependencies and order-sensitive items. Do not disguise a multi-quarter programme as one small task.
- Include negative hypotheses and measurement improvements where useful; better detection of ineffective changes is itself valuable.
- Deduplicate against existing code, roadmaps, open issues, previous injection batches, and other items in the current batch.
- Conduct a critical review: challenge assumptions, look for simpler solutions, identify likely failure modes, and remove proposals whose benefits cannot be tested.
- Score each item (for example 1–5) for expected impact, evidence strength, feasibility, and testability. Scores prioritize review; they do not authorize execution.

## Package format and handoff

Produce a human-readable package plus a machine-readable representation (JSON or JSONL) with the same content. Include a manifest containing:

- package ID and preparation date;
- requested and delivered item counts;
- source repositories and exact revisions inspected;
- contributing models/assistants where known;
- item IDs, target assignments, and dependency graph;
- deduplication and quality-review summary;
- known evidence gaps.

The Owner manually hands the package to Aether. The receiving agent must validate the package schema, provenance, target, dependencies, and item integrity before use. Malformed, duplicated, stale, unsupported, or unsafe items are quarantined or rejected with a reason; do not silently repair substantive content.

The package is a proposal queue, not a command to apply all 100 changes. Aether may prioritize, split, defer, adapt, or reject items based on its own architecture and current state. It should retain the original proposal and record any adaptation. No proposal may bypass the existing twin-only cross-evolution trial, candidate isolation, Lab evaluation, size limits, independent review, rollback, or release/promotion gates. An item that would require changing the current authorization boundary must be held for an explicit Owner decision.

## Execution and independent evaluation

- Reverse and Genesis process the injections independently using their own mechanisms and repository rules.
- Do not copy one agent's implementation into the other merely to create symmetry.
- Keep each injection linked to its candidate IDs, source digests, parent/baseline, tests, evaluator and suite versions, seeds/budgets, run IDs, verdicts, and rollback outcome.
- Lab remains the neutral evaluator. The proposer, implementer, and evaluator must not collapse into one self-approval role.
- A proposal is successful only when the required independent evaluation demonstrates improvement over a pinned baseline without violating protected capability floors or safety constraints.
- Rejected, inconclusive, timed-out, malformed, regressive, or unevaluated proposals are not successes. Preserve the reason and do not inflate success rates.
- The package size (100 by default) is a planning default, not an execution batch-size requirement. Agents may process work in safe bounded units under their existing budgets and gates.

## Learning from injections

Aether should learn from the full lifecycle, not merely receive a list of tasks. For every injection, preserve a structured outcome record:

1. Original proposal and provenance.
2. Agent-specific interpretation and implementation plan.
3. Accepted, adapted, deferred, rejected, failed, or inconclusive status.
4. Candidate and baseline identities, test/evaluation evidence, and measured deltas.
5. Failure and rejection reasons, regressions, resource cost, and rollback evidence.
6. Reusable lessons: which assumptions held, which mechanisms worked, which approaches failed, and under what conditions.
7. Links to follow-up experiments or later injections that build on the result.

Feed verified outcomes into Aether's existing learning/evidence stores and future strategy selection. Treat these as evidence-backed experience, not as automatic changes to model weights or proof that a model has become more capable. Aether may update learned policies, skills, search priorities, or memory only through its existing validation and governance paths. Never train on unverified claims as if they were successful outcomes.

Future assistants preparing a batch must review prior injection outcomes to avoid repeating failed ideas, identify successful patterns, and propose principled follow-ups. Preserve negative results: a well-documented failure can prevent repeated wasted experiments.

## Manual review cycle

The Owner decides when to request a package and when to inspect results. No elapsed-time targets or recurring cadence are defined here.

After Aether has had sufficient opportunity to process a package, the Owner may ask an assistant to review it. The reviewer should compare actual outcomes with the original hypotheses, quantify accepted improvements and regressions, inspect deferred/rejected items, verify evidence integrity, and recommend the next strategic questions. Do not infer success from a workflow being green or from a candidate merely being generated.

## Non-goals

This protocol does not enable live self-modification, alter the current cross-evolution trial scope, create a scheduled process, weaken security gates, grant Lab promotion authority, or require either agent to accept any proposal. It defines a repeatable human-directed path for importing stronger external engineering ideas and learning from their measured outcomes.
