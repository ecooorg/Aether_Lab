# Self-Improvement Documentation Synchronization

## Four-repository scope

The shared self-improvement documentation is maintained on `main` in exactly:
1. `ecooorg/Aether_Genesis`
2. `ecooorg/Aether_Reverse`
3. `ecooorg/Aether_Lab`
4. Private `ecooorg/Aether-data`

## Shared paths

All four repositories must contain identical copies of the seven specialized Markdown specifications, `SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md`, `SELF_IMPROVEMENT_REQUIREMENTS.json`, `SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md`, this document and `SELF_IMPROVEMENT_SYNC.json`.

## Responsibilities

- **Genesis:** owns its implementation and Stage A/Stage B gates.
- **Reverse:** owns its implementation and GROUND/TRACE/A2, security and release gates.
- **Lab:** owns neutral intake, isolation, evaluation and evidence; it cannot promote either agent.
- **Aether-data:** private archival mirror only; no runtime or execution authority.

## Synchronization procedure

1. Prepare one coherent documentation revision.
2. Apply identical shared-file contents to all four `main` branches in the same delivery.
3. Update implementation status only from evidence produced by the owning repository.
4. Run Shared Core integrity, structure, documentation and applicable CI checks in each repository. Aether-data may have no CI; verify file presence and content equality directly.
5. Compare every shared path across all four repositories.
6. Report synchronized only after every repository is verified. A partial rollout is **UNSYNCHRONIZED**.

Never create long-lived branches for this process. Never copy private data from Aether-data into a public repository.

## Interpretation safeguards

A shared specification is not implementation. A matrix status in one repository does not automatically apply to another. The Lab candidate benchmark is not a complete agent-capability benchmark. Aether-data copies are archival only. Shared documents do not create shared execution state, cross-agent trust or promotion authority.
