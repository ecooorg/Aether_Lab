# Synchronization of what the repositories share

## 1. Canonical publication source

`ecooorg/Aether`, branch `main`, directory `docs/`, is the sole canonical publication source for everything the repositories share. Shared changes originate here. No mirror repository may independently publish a competing revision.

Aether is a documentation publisher and governance repository. It is not a fourth research implementation, an evaluator, a runtime host or an operational data store. The public Control Center entry point remains separate from the private operational data boundary.

## 2. Four-repository mirror scope

The canonical documents are distributed as byte-identical mirrors to exactly these repositories:

1. `ecooorg/Aether_Genesis`
2. `ecooorg/Aether_Reverse`
3. `ecooorg/Aether_Lab`
4. Private `ecooorg/Aether-data`

The canonical source in Aether is additional to these four mirrors. Every path listed in `SELF_IMPROVEMENT_SYNC.json` must have identical content in Aether and all four mirror `main` branches.

## 3. Shared paths

Published to every mirror: the generated `AGENTS.md`, this contract with `SELF_IMPROVEMENT_SYNC.json`, the shared classifier and the mirror checker; some mirrors also get tools and schemas named in `scripts/publish.py`.

The former suite of general rules (system specification, model orchestration, roles, lifecycle, capability evaluation, evolution memory, documentation compliance, requirements, traceability matrix) was retired by the Owner on 2026-12-28 and is archived in private `Aether-data` under `archive/documentation-cleanup/2026-12-28/Aether/docs/`. The documents of the current program are listed in [the index of ecooorg/Aether](https://github.com/ecooorg/Aether/blob/main/docs/INDEX.md) and are linked, not copied.

## 4. Shared code contract

The provider-neutral fail-closed outcome classifier remains a separate shared executable contract. Its canonical source path is `aether_shared_outcomes.py`; it is mirrored in the four repositories and the active runtime adapters are:
- Genesis: `src/aether_genesis/self_improvement_outcomes.py`
- Reverse: `aether/core/self_improvement_outcomes.py`
- Lab: `polygon/self_improvement_outcomes.py`
- Aether-data: canonical private classifier copy only; no runtime adapter, agent execution or promotion authority.

The publisher copies the source to every declared runtime path. Local tests must prove each runtime copy equals it. It returns:

- **PASSED** only when evaluation is complete, authorization is present, candidate identity is explicitly matched and no failure records exist;
- **REJECTED** only for an explicit candidate-negative result, or a nominal success that carries failure records;
- **BLOCKED** for missing authorization, identity mismatch, refusal, disabled execution, malformed controls or unknown status;
- **INCONCLUSIVE** for incomplete work, timeout, unavailable evaluator and generic failure. A generic failed status is not enough to infer a candidate defect.

This classifier normalizes evidence only; it does not authorize execution, writes, releases or promotion. This code contract is distinct from the documentation publication set in `shared_files`.

## 5. Responsibilities

- **Aether:** sole publisher of shared rules, the goals, the plan and the roadmap; owns the publication evidence.
- **Genesis and Reverse:** frozen; they hold the originals of the earlier agents and the champion of the closed line, with their security and release gates.
- **Lab:** the islands, their judge and the workshop of the agent; it promotes nothing.
- **Aether-data:** private operational data and archival store. Workflows in the other repositories may access only documented paths; no application code or GitHub Actions workflow runs there.

## 6. Publication procedure

1. Change the sources in Aether: `agents/`, `docs/`, `aether_shared_outcomes.py` or `mirror-assets/`. After editing `agents/`, run `python scripts/publish.py render`. A Shared Core or AI-only contract change needs Owner approval and the matching digest in the manifest.
2. `publish-mirrors.yml` runs `scripts/publish.py`. It generates every managed file from canon, records their SHA-256 values in the mirror's `AETHER_SYNC_LOCK.json`, commits once per mirror and retries a rejected push on the new head. Publication across repositories is not atomic: a partial run is unsynchronized until a rerun succeeds.
3. In each mirror, `.github/scripts/agents-core-check.mjs` compares the managed files with the lock. Aether-data runs no CI and is checked from Aether.
4. After each publication and daily, `shared-docs-sync.yml` compares every mirror with canon. Only after that succeeds does it write `docs/SYNC_EVIDENCE.json` with the canonical revision, mirror revisions and per-file digests. Nobody edits that file by hand.
5. `data-archive-integrity.yml` verifies the private archive independently, so archive drift and document drift never fail each other.

Never report synchronized without that successful verification. Never create long-lived branches for this process. Never copy private Aether-data contents into a public repository.

## 7. Interpretation safeguards

A shared document is not an implementation. Shared documents create no shared execution state, no trust between agents and no promotion authority.
