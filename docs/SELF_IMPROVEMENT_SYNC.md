# Self-Improvement Documentation Synchronization

## 1. Canonical publication source

`ecooorg/Aether`, branch `main`, directory `docs/`, is the sole canonical publication source for the shared self-improvement documentation suite. Shared normative changes originate here. No mirror repository may independently publish a competing revision.

Aether is a documentation publisher and governance repository. It is not a fourth research implementation, an evaluator, a runtime host or an operational data store. The public Control Center entry point remains separate from the private operational data boundary.

## 2. Four-repository mirror scope

The canonical documents are distributed as byte-identical mirrors to exactly these repositories:

1. `ecooorg/Aether_Genesis`
2. `ecooorg/Aether_Reverse`
3. `ecooorg/Aether_Lab`
4. Private `ecooorg/Aether-data`

The canonical source in Aether is additional to these four mirrors. Every path listed in `SELF_IMPROVEMENT_SYNC.json` must have identical content in Aether and all four mirror `main` branches.

## 3. Shared paths

The shared set consists of the system specification, six specialized normative specifications, the machine-readable requirements registry, the requirement-to-implementation traceability matrix, this synchronization contract and `SELF_IMPROVEMENT_SYNC.json`. Generated `AGENTS.md` files, the shared classifier and the mirror checker are published by the same process.

The traceability matrix keeps implementation status repository-specific and evidence-backed. Copying a specification never means that a component is implemented.

## 4. Shared code contract

The provider-neutral fail-closed outcome classifier remains a separate shared executable contract. Its canonical source path is `aether_shared_outcomes.py`; it is mirrored in the four repositories and the active runtime adapters are:
- Genesis: `src/aether_genesis/self_improvement_outcomes.py`
- Reverse: `aether/core/self_improvement_outcomes.py`
- Lab: `polygon/self_improvement_outcomes.py`
- Aether-data: canonical private classifier copy only; no runtime adapter, agent execution or promotion authority.

The publisher copies the source to every declared runtime path. Local tests must prove each runtime copy equals it. This classifier normalizes evidence only; it does not authorize execution, writes, releases or promotion. This code contract is distinct from the documentation publication set in `shared_files`.

## 5. Responsibilities

- **Aether:** sole publisher of shared strategy, governance contracts and normative documents; owns the canonical Roadmap and publication evidence.
- **Genesis:** owns its independent self-improvement implementation, P0–P6 work and Stage A/Stage B gates.
- **Reverse:** owns its independent self-improvement implementation, local engineering packages, code-analysis capabilities and its security/release gates.
- **Lab:** owns neutral intake, isolation, evaluation and evidence; it cannot promote either competitor.
- **Aether-data:** private operational data and archival store. Workflows in the other repositories may access only documented paths; no application code or GitHub Actions workflow runs there.

## 6. Publication procedure

1. Change the sources in Aether: `agents/`, `docs/`, `aether_shared_outcomes.py` or `mirror-assets/`. After editing `agents/`, run `python scripts/publish.py render`. A Shared Core or AI-only contract change needs Owner approval and the matching digest in the manifest.
2. `publish-mirrors.yml` runs `scripts/publish.py`. It generates every managed file from canon, records their SHA-256 values in the mirror's `AETHER_SYNC_LOCK.json`, commits once per mirror and retries a rejected push on the new head. Publication across repositories is not atomic: a partial run is unsynchronized until a rerun succeeds.
3. In each mirror, `.github/scripts/agents-core-check.mjs` compares the managed files with the lock. Aether-data runs no CI and is checked from Aether.
4. After each publication and daily, `shared-docs-sync.yml` compares every mirror with canon. Only after that succeeds does it write `docs/SYNC_EVIDENCE.json` with the canonical revision, mirror revisions and per-file digests. Nobody edits that file by hand.
5. `data-archive-integrity.yml` verifies the private archive independently, so archive drift and document drift never fail each other.

Never report synchronized without that successful verification. Never create long-lived branches for this process. Never copy private Aether-data contents into a public repository.

## 7. Interpretation safeguards

A shared specification is not implementation. A matrix status in one repository does not automatically apply to another. The Lab candidate benchmark is not a complete whole-agent capability benchmark. Aether-data has no agent execution or promotion authority; it stores private operational data and archives. Shared documents do not create shared execution state, cross-agent trust or promotion authority.
