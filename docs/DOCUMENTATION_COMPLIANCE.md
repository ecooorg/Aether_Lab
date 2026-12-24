# Documentation Compliance Gate

**Topic owner:** this document. **Parent:** [Self-Improvement System Specification](SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md).  
**Status:** target gate specification. Existing checks enforce only the controls explicitly named by each repository.

## 1. Purpose

Keep documentation unambiguous, navigable, internally consistent, machine-checkable where practical and aligned with implementation. Documentation serves both AI agents and the Owner: normative contracts must be precise and testable, while owner-facing dashboards and summaries must be readable, navigable and derived from canonical data. No human programmer, maintainer, reviewer or operator participates in repository engineering.

## 2. Required checks

A complete future gate MUST check:
1. **Navigation and owner usability:** every live Markdown document is registered in the repository map; local links resolve; owner-facing entry points expose the canonical Roadmap, execution register and relevant Control Center without requiring the Owner to inspect raw implementation files.
2. **Size/structure:** each document stays within its declared budget and required metadata/headings exist.
3. **Single source of truth:** each topic has one owner document; other documents link rather than copy competing rules/status.
4. **Normative clarity:** roles, inputs, outputs, authority, transitions and failure behavior are explicit; MUST/SHOULD/MAY are defined.
5. **Traceability:** every machine-readable requirement points to a source document and verification method.
6. **Implementation parity:** every claim labelled implemented has code and relevant test/workflow evidence; planned behavior is not described as live.
7. **Status consistency:** cross-project requirement status is recorded only in the shared traceability matrix with exact-SHA evidence anchors; project-local actionable task state is recorded only in root `NEXT.md`; runtime implementation truth remains in code, configuration, tests, workflows and exact-SHA evidence. Historical evidence is not rewritten.
8. **Safety consistency:** no document weakens Shared Core, security, privacy, authorization, stage or promotion gates.
9. **Language/hygiene:** repository language, formatting, secret scanning and link checks pass.
10. **Exact revision:** checks identify the exact commit SHA.
11. **Archive hygiene:** superseded plans, stale status snapshots, retired specifications and documents that no longer serve an owner, runtime, audit or evidence purpose are moved verbatim to private Aether-data; active tests and indexes are updated so they do not require archived paths.

## 3. Requirement registry

SELF_IMPROVEMENT_REQUIREMENTS.json is the machine-readable registry. Each requirement has a stable ID, normative rule, applicability, source and verification contract. It is not an authorization engine. Reject duplicate/missing IDs, unknown targets, missing sources, unsupported verification methods, empty rules and runtime-enforcement claims without implementation references.

## 4. Change procedure

For each normative change: update owner document and registry; update map and size budget; update cross-references; add/adjust deterministic checks; run relevant checks; record exact commit and CI evidence in the authoritative ledger. Avoid duplicated explanations; link to the owner document.

## 5. Failure behavior

Broken links, missing registry sources, duplicate IDs, invalid registry, over-budget docs or known conflicts fail the documentation gate. Fix the cause or record a genuine blocker. If semantic conflict cannot be resolved from higher-precedence docs, escalate; never choose the more permissive interpretation.

## 6. Current enforcement boundary

Reverse already has a documentation budget test and structure workflow enforcing registration, size limits and repository structure. Genesis has an English-artifact check and normal CI. These do not prove full semantic parity between every normative statement and runtime behavior. The complete gate remains planned until missing checks are implemented and verified.
