# Self-Improvement Documentation Synchronization

## Four-repository scope

The shared self-improvement documentation is maintained on `main` in exactly:
1. `ecooorg/Aether_Genesis`
2. `ecooorg/Aether_Reverse`
3. `ecooorg/Aether_Lab`
4. Private `ecooorg/Aether-data`

## Shared paths

All four repositories must contain identical copies of the seven specialized Markdown specifications, `SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md`, `SELF_IMPROVEMENT_REQUIREMENTS.json`, `SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md`, this document and `SELF_IMPROVEMENT_SYNC.json`.

## Shared code contract

The first executable contract is the provider-neutral fail-closed outcome classifier. Its canonical source is `aether_shared_outcomes.py`, byte-identical in all four repositories. Active runtime adapters are also byte-identical:
- Genesis: `src/aether_genesis/self_improvement_outcomes.py`
- Reverse: `aether/core/self_improvement_outcomes.py`
- Lab: `polygon/self_improvement_outcomes.py`
- Aether-data: canonical private classifier copy only; no runtime adapter for this classifier and no agent execution or promotion authority.

Update the canonical source and every active runtime copy in the same delivery. Local tests must prove each runtime copy equals its canonical source. The Aether-data copy is a private canonical source mirror, not an active runtime adapter. This contract classifies evidence only; it does not authorize execution, writes, releases or promotion.

## Responsibilities

- **Genesis:** owns its implementation and Stage A/Stage B gates.
- **Reverse:** owns its implementation and GROUND/TRACE/A2, security and release gates.
- **Lab:** owns neutral intake, isolation, evaluation and evidence; it cannot promote either agent.
- **Aether-data:** private operational data and archival store; workflows in the other repositories may read and write documented paths, but no application code or GitHub Actions workflow runs there.

## Synchronization procedure

1. Prepare one coherent documentation revision.
2. Apply identical shared-file contents to all four `main` branches in the same delivery.
3. Update implementation status only from evidence produced by the owning repository.
4. Run Shared Core integrity, structure, documentation and applicable CI checks in each repository. Aether-data may have no CI; verify file presence and content equality directly.
5. Compare every shared path across all four repositories.
6. Report synchronized only after every repository is verified. A partial rollout is **UNSYNCHRONIZED**.

Never create long-lived branches for this process. Never copy private data from Aether-data into a public repository.

## Interpretation safeguards

A shared specification is not implementation. A matrix status in one repository does not automatically apply to another. The Lab candidate benchmark is not a complete agent-capability benchmark. Aether-data has no agent execution or promotion authority; it stores private operational data and archives. Shared documents do not create shared execution state, cross-agent trust or promotion authority.
