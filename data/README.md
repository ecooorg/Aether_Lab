# Aether Lab data layout

The public `ecooorg/Aether_Lab` repository is the neutral evaluator. Its permanent public data is limited to the Genesis Stage B shadow population under `evolution/genesis/` and this directory's `MANIFEST.json`. The public repository has a 100 MB size budget.

## Private operational data

Operational evidence and collected run data live on `main` of private `ecooorg/Aether-data`:

| Aether-data path | Contents | Writer / access |
|---|---|---|
| `lab/lab-ledger/` | Task contract, hash-chained evidence, status, reports, accepted candidates and signed checkpoints | Lab workflows through `ops/store.py get/change/put` |
| `lab/ace-ledger/` | Current ACE learning state | ACE finalize workflow through `ops/store.py` |
| `lab/ace-history/` | ACE change journal, diffs, snapshots and indexes | ACE finalize/history tooling |
| `artifacts/` | Archived workflow artifact objects and manifests | `data-archive.yml` |
| `branches/` | Verified copies of retired non-disposable branches | `data-archive.yml` |
| `slices/` | Daily compressed slices of cumulative run files | `data-archive.yml` |
| `logs/<repository>/workflow-logs/` | Workflow logs for Reverse, Genesis and Lab | `archive_workflow_logs.yml` |
| `chat/messages.jsonl` | Exported owner chat records | OIDC-authenticated chat export in `data-archive.yml` |
| `reverse/` and `reverse/memory-slices/` | Reverse live memory database and its daily slices | Reverse workflows via `scripts/memory_store.py` |

Aether-data is a private data repository, not an execution host: application code and GitHub Actions workflows do not run there. Workflows in the project repositories use scoped tokens to access documented paths. Private data is not copied into this public repository.

## Local working copies

Lab workflows materialize private stores into local paths such as `data/lab-ledger/`, `data/ace-ledger/` and `data/ace-history/` while a job runs. Those paths are working copies only; the permanent stores are `Aether-data/lab/<name>/`. The store adapter refuses to overwrite a store changed since it was fetched and fails closed if the projected Aether-data source payload exceeds 200 MiB.

The archive workflow has a separate 300 MiB source-tree guard for Aether-data. Reverse's source-size guard also measures Aether-data against its 300 MiB limit. These checks serve different workflows and must not be treated as interchangeable. Do not raise either limit or prune private data without the Owner's approval.

## Public population and manifests

`evolution/genesis/` contains the unpacked Genesis Stage B shadow population, its generation history and artifact metadata. The hourly archive workflow refreshes it from the newest Genesis population artifact. `data/MANIFEST.json` describes only the public Lab `data/` directory. A separate root `MANIFEST.json` in Aether-data describes the private repository.

## Restore

- Private Lab/ACE stores are restored from Aether-data `main`; use `ops/store.py get <store-name> <target>` to materialize a store.
- Public Genesis shadow population is restored from this repository's `data/evolution/genesis/` history and manifest.
- Archived workflow artifacts and logs are restored from their manifests and content-addressed objects in Aether-data.
