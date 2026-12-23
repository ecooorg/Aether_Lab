# Self-Improvement Requirement-to-Implementation Traceability Matrix

**Version:** 1.3.0. **Normative registry:** [SELF_IMPROVEMENT_REQUIREMENTS.json](SELF_IMPROVEMENT_REQUIREMENTS.json). Statuses are evidence-based snapshots, not promises.

Status codes: **D** documented only; **P** partial implementation; **N** not implemented; **A** archival only.

| ID | Requirement | Genesis | Reverse | Lab | Aether-data |
|---|---|---|---|---|---|
| SIS-001 | Precedence and fail-closed conflicts | D — AGENTS/Core, policy docs | D — AGENTS/Core, policy docs | D — AGENTS/Core, neutral rules | A — Core snapshot |
| SIS-002 | Separate code and learning evolution | P — bounded Stage A/B, M4/M5 | P — separate evolution and memory subsystems | P — candidate evaluation only | A |
| SIS-003 | Capability-based MR0–MR3 model routing | P — deterministic router and profile validation; measured production profiles and live qualification remain absent | P — router and model-profile registry exist; registry remains empty pending independent measurements | N — no agent-routing authority | A |
| SIS-004 | No silent downgrade below required MR tier | N | N | N | A |
| SIS-005 | Seven roles with explicit permissions | P — seven distinct injected handlers and versioned contracts; provider-backed qualification incomplete | P — seven role adapters and contracts; measured-profile qualification incomplete | N — neutral evaluator, not a seven-role agent runtime | A |
| SIS-006 | Proposer/implementer cannot solely evaluate/approve | P — inert proposal and separate gates | P — critic/evolution controls, full role provenance absent | P — intake, isolated execution, parent-side judge | A |
| SIS-007 | Explicit lifecycle transitions and artifacts | P — experiment/evolution lifecycle | P — GROUND/TRACE/A2 and evolution controls | P — submission/evaluation/evidence lifecycle | A |
| SIS-008 | Malformed, incomplete, timeout and evaluator errors never pass | P — packaged classifier integrated with EvaluationReport; identity must be explicit | P — packaged classifier and adversarial contract tests; native evolution adapter remains next | P — evidence ledger enforces accepted/rejected/refused/failed mapping | A — canonical classifier mirror only |
| SIS-009 | Agent capability distinct from product benchmarks | N — agent-level suite absent | N — product benchmarks are not agent capability | N — candidate benchmark is not whole-agent capability | A |
| SIS-010 | Fair comparison binds baseline, candidate, suite, evaluator, config, seeds, budgets | P — replay manifests; model/config binding incomplete | P — benchmark provenance; full capability manifest absent | P — task/candidate/project/evaluator binding | A |
| SIS-011 | ECI advisory/disabled until calibrated | N — not implemented/calibrated | N — not implemented/calibrated | N | A |
| SIS-012 | Provenance-bound knowledge with applicability limits | P — declarative skills and strategy memory | P — persistent cognitive memory; unified schema absent | P — ACE/evidence state, not common memory contract | A |
| SIS-013 | Retain and distinguish rejected/inconclusive outcomes | P — evidence and proposal outcome records | P — evolution/run records; common taxonomy incomplete | P — append-only verdicts and reasons | A |
| SIS-014 | Receiver independently revalidates cross-agent transfer | P — receiver validation and decision recording exist; patch application/rollback transitions remain incomplete | P — receiver validation states and ledger exist; complete independent acceptance evidence remains open | N — neutral evaluator is not a receiving agent and has no promotion authority | A |
| SIS-015 | Every requirement maps to source and verification | P — registry, matrix and sync tests | P — registry, matrix and sync tests | P — local mirror test verifies registry, manifest and matrix; not runtime compliance | A — mirrored docs |
| SIS-016 | Immutable safety envelope; no self-granted authority | P — Stage B/security/promotion gates | P — GROUND/TRACE/A2 and live-evolution-disabled boundaries | P — no promotion/write authority | A — no runtime authority |
| SIS-017 | Four-repository documentation synchronization | P — shared files, Shared Core, AI-only contract and byte parity are verified on each publication | P — shared files and local mirror checks pass on the published revision | P — shared files and local mirror checks pass on the published revision | P — private mirror and archive manifest are checked directly on publication |

## Evidence anchors

- **Genesis:** `src/aether_genesis/generation.py`, `src/aether_genesis/evolution.py`, `src/aether_genesis/patches.py`, `src/aether_genesis/manifests.py`, `src/aether_genesis/model_orchestration.py`, `src/aether_genesis/transfer_validation.py`, `src/aether_genesis/providers/gemini.py`, `scripts/propose_gemini_candidate.py`, `tests/test_self_improvement_docs.py`. MR routing, seven-role orchestration and receiver-validation components are partial; measured production profiles, complete transfer application/rollback and agent-level capability evaluation remain unqualified. Stage B remains NO-GO.
- **Reverse:** `aether/core/evolution.py`, `aether/core/transfer_validation.py`, `aether/llm/gemini_client.py`, `config/model_profiles.json`, `aether/config/settings.yaml`, `docs/AI_EXECUTION_POLICY.md`, `docs/SECURITY.md`, `tests/aether/test_docs_budget.py`, `tests/aether/test_workflow_safety.py`. Router, role adapters and receiver validation are partial; the model-profile registry is empty pending independent measurements, and complete transfer acceptance remains unverified. GROUND/TRACE/A2 and global live-evolution-disabled boundaries remain controlling.
- **Lab:** `polygon/submission.py`, `config/projects.json`, `polygon/isolation.py`, `polygon/evaluate.py`, `polygon/benchmark.py`, `polygon/evidence.py`. The Lab evaluates submissions; it does not measure complete agent capability or authorize promotion.
- **Aether-data:** private archival mirror governed by `AGENTS.md`; no runtime, router, evaluator or promotion authority.

## Evidence snapshot

**Observed 2026-12-23 UTC.** These are immutable source revisions and verification results for this matrix revision, not claims about a later branch head. A subsequent source change requires a new exact-SHA evidence snapshot before changing a status.

| Repository | Source revision | Verification observed on that revision |
|---|---|---|
| Aether | `65d5be10fa2fb3e194046da7af6d65a677081f7d` | Shared documentation synchronization run `51283220589`, attempt 2: success; all 11 shared files, Shared Core v8, AI-only contract, documentation hierarchy, archive provenance and private Aether-data manifest verified. |
| Genesis | `059d57023387262f2e1114900fde85dbd2c69988` | CI run `51283027123`: success; source-payload guard run `51283027099`: success. |
| Reverse | `7859f0c9057229b77f21a699bb33d4ada31aef7d` | Capabilities `51282923472`, Structure `51282923545`, Supply chain `51282923477` and source-payload guard `51282923475`: success. |
| Lab | `c4343042c33f2e1f8eb6a0b44739a407a85a54f2` | Lab CI run `51283050383`: success, including Python tests and ACE checks. |
| Aether-data | `8d9ec97c93e1ca90bbd23463ca0099e4c536ee60` | Private tree, all archive provenance entries, root manifest and all four shared-document mirrors verified by Aether synchronization run `51283220589`, attempt 2. No CI/workflow runs in Aether-data by policy. |

## Acceptance gate

A requirement may be marked implemented and verified only when the owning repository provides: (1) named implementation entry point and versioned schema/config; (2) positive and relevant negative tests; (3) tests proving prohibited authority paths remain unavailable; (4) green exact-revision CI; (5) reproducible evidence binding code revision, evaluator, configuration, model/provider if used, seeds and budgets; and (6) an updated cross-project milestone in `ecooorg/Aether/AETHER_DEVELOPMENT_ROADMAP.md` only when the cross-project milestone scope, dependency, order or acceptance criteria changed, and an updated matrix entry. Local execution tasks belong only in the owning project's root `NEXT.md`; do not create or update a local roadmap. A passing documentation check proves document integrity only. Never infer implementation from copied files, unrelated benchmarks, model self-report or another repository's result.
