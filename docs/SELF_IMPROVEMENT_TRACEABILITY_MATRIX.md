# Self-Improvement Requirement-to-Implementation Traceability Matrix

**Version:** 1.2.0. **Normative registry:** [SELF_IMPROVEMENT_REQUIREMENTS.json](SELF_IMPROVEMENT_REQUIREMENTS.json). Statuses are evidence-based snapshots, not promises.

Status codes: **D** documented only; **P** partial implementation; **N** not implemented; **A** archival only.

| ID | Requirement | Genesis | Reverse | Lab | Aether-data |
|---|---|---|---|---|---|
| SIS-001 | Precedence and fail-closed conflicts | D — AGENTS/Core, policy docs | D — AGENTS/Core, policy docs | D — AGENTS/Core, neutral rules | A — Core snapshot |
| SIS-002 | Separate code and learning evolution | P — bounded Stage A/B, M4/M5 | P — separate evolution and memory subsystems | P — candidate evaluation only | A |
| SIS-003 | Capability-based MR0–MR3 model routing | N — router planned only | N — router planned only | N — no routing authority | A |
| SIS-004 | No silent downgrade below required MR tier | N | N | N | A |
| SIS-005 | Seven roles with explicit permissions | D — role contract only | D — role contract only | D — roles do not alter judge authority | A |
| SIS-006 | Proposer/implementer cannot solely evaluate/approve | P — inert proposal and separate gates | P — critic/evolution controls, full role provenance absent | P — intake, isolated execution, parent-side judge | A |
| SIS-007 | Explicit lifecycle transitions and artifacts | P — experiment/evolution lifecycle | P — GROUND/TRACE/A2 and evolution controls | P — submission/evaluation/evidence lifecycle | A |
| SIS-008 | Malformed, incomplete, timeout and evaluator errors never pass | P — packaged classifier integrated with EvaluationReport; identity must be explicit | P — packaged classifier and adversarial contract tests; native evolution adapter remains next | P — evidence ledger enforces accepted/rejected/refused/failed mapping | A — canonical classifier mirror only |
| SIS-009 | Agent capability distinct from product benchmarks | N — agent-level suite absent | N — product benchmarks are not agent capability | N — candidate benchmark is not whole-agent capability | A |
| SIS-010 | Fair comparison binds baseline, candidate, suite, evaluator, config, seeds, budgets | P — replay manifests; model/config binding incomplete | P — benchmark provenance; full capability manifest absent | P — task/candidate/project/evaluator binding | A |
| SIS-011 | ECI advisory/disabled until calibrated | N — not implemented/calibrated | N — not implemented/calibrated | N | A |
| SIS-012 | Provenance-bound knowledge with applicability limits | P — declarative skills and strategy memory | P — persistent cognitive memory; unified schema absent | P — ACE/evidence state, not common memory contract | A |
| SIS-013 | Retain and distinguish rejected/inconclusive outcomes | P — evidence and proposal outcome records | P — evolution/run records; common taxonomy incomplete | P — append-only verdicts and reasons | A |
| SIS-014 | Receiver independently revalidates cross-agent transfer | N | N | N — neutral comparison is not transfer validation | A |
| SIS-015 | Every requirement maps to source and verification | P — registry, matrix and sync tests | P — registry, matrix and sync tests | P — local mirror test verifies registry, manifest and matrix; not runtime compliance | A — mirrored docs |
| SIS-016 | Immutable safety envelope; no self-granted authority | P — Stage B/security/promotion gates | P — GROUND/TRACE/A2 and live-evolution-disabled boundaries | P — no promotion/write authority | A — no runtime authority |

| SIS-017 | Four-repository documentation synchronization | P — shared files and local manifest test; cross-repo equality is checked per delivery | P — shared files and local manifest test; cross-repo equality is checked per delivery | P — local mirror test; cross-repo equality is checked per delivery | P — private archival mirror; content equality is checked per delivery |

## Evidence anchors

- **Genesis:** `src/aether_genesis/generation.py`, `src/aether_genesis/evolution.py`, `src/aether_genesis/patches.py`, `src/aether_genesis/manifests.py`, `src/aether_genesis/providers/gemini.py`, `scripts/propose_gemini_candidate.py`, `tests/test_self_improvement_docs.py`. Stage B remains NO-GO. MR routing, seven-role orchestration and agent-level capability suite are not implemented.
- **Reverse:** `aether/core/evolution.py`, `aether/config/settings.yaml`, `docs/AI_EXECUTION_POLICY.md`, `docs/SECURITY.md`, `tests/aether/test_docs_budget.py`, `tests/aether/test_workflow_safety.py`. GROUND/TRACE/A2 and global live evolution-disabled boundaries remain controlling.
- **Lab:** `polygon/submission.py`, `config/projects.json`, `polygon/isolation.py`, `polygon/evaluate.py`, `polygon/benchmark.py`, `polygon/evidence.py`. The Lab evaluates submissions; it does not measure complete agent capability or authorize promotion.
- **Aether-data:** private archival mirror governed by `AGENTS.md`; no runtime, router, evaluator or promotion authority.

## Acceptance gate

A requirement may be marked implemented and verified only when the owning repository provides: (1) named implementation entry point and versioned schema/config; (2) positive and relevant negative tests; (3) tests proving prohibited authority paths remain unavailable; (4) green exact-revision CI; (5) reproducible evidence binding code revision, evaluator, configuration, model/provider if used, seeds and budgets; and (6) an updated cross-project milestone in `ecooorg/Aether/AETHER_DEVELOPMENT_ROADMAP.md` only when the cross-project milestone scope, dependency, order or acceptance criteria changed, and an updated matrix entry. Local execution tasks belong only in the owning project's root `NEXT.md`; do not create or update a local roadmap. A passing documentation check proves document integrity only. Never infer implementation from copied files, unrelated benchmarks, model self-report or another repository's result.
