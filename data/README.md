# Aether data archive

Home of the data produced by the Aether agents (Aether_Reverse, Aether_Genesis) and by this lab
(Core C2). `main` is the only permanent branch of every repository (owner decision 2026-12-19): the data branches
were replaced by the stores below, folders of this `main`. The agent repositories hold the agents: their code,
evolution commits and the small state they read at start-up. Lab workflows read and write a store with
`ops/store.py`; `.github/workflows/data-archive.yml` (hourly, :33) copies the run artifacts of all three repositories
here and writes the manifest.

## Moved to Aether-data (owner decision 2026-12-20)

The three Aether repositories stay light; everything collected that no running process reads lives in the private
`ecooorg/Aether-data` (no workflows or checks there), under the same relative paths: `artifacts/`, `slices/`,
`branches/` and `logs/<repo>/workflow-logs/`. `data-archive.yml` and `archive_workflow_logs.yml` write there; the
table below names those four stores by their old `data/` paths. Still here, because running processes read or write
them: `lab-ledger/`, `ace-ledger/`, `ace-history/` and `evolution/genesis/`. Bot branches (dependabot) are no longer
copied. The size budget applies to what remains here; `data/MANIFEST.json` covers it, and Aether-data has its own
`MANIFEST.json` (depth 1).

## Moved to Aether-data (owner decision 2026-12-21)

`lab-ledger/`, `ace-ledger/` and `ace-history/` now live in `ecooorg/Aether-data` under `lab/<name>/` (`ops/store.py`). Only `evolution/genesis/` and the manifest stay here.

## Size budget (Core C2, owner decision 2026-12-19)

The whole repository stays under 100 MB. Cumulative files (agent `memory.db`, trial state) are kept only as **slices**:
one xz copy per finished UTC day under `slices/<repo>/<family>/<file>/<day>.xz`, thinned by tiers (every day for the last
3 days, one per week up to 38 days, one per month beyond; the newest slice of a file always stays; 40 MB budget).
Run artifacts: every file of every run of the last 3 days; older runs keep their stored files only for the newest
run of a family per kept day (weekly up to 38 days, monthly beyond), and every run keeps its manifest (hashes, sizes).
Not stored at all: copies of the ACE state (`world_model.json`, `skills/` of `ace-experiment`; the state is in
`ace-ledger/`), cumulative Genesis state (`genesis-population`, `lab-submissions-history`), the per-seed files of
the Stage A matrix (its summary and evidence manifest are kept) and any single file over 1 MB. The archive run warns
when `data/` packs to more than 80 MB. Workflow logs: failed runs in full for 7 days, other runs for 2 days, then only their line in
`logs/<repo>/workflow-logs/_index/<day>.tsv` stays. Copies of data that live elsewhere (`branches/*/workflow-logs`,
`ace-ledger`, `lab-ledger`, `archive`) and disposable-branch snapshots are not kept. `ops/data-archive/prune.py` runs in
every archive run; `squash-history.yml` drops the Git history of `data/` weekly. The retired labs' archives
were removed on 2026-12-19.

## Why the lab pulls instead of the agents pushing

The agents change their own code. They get no write access to this archive: only the lab's archive job holds
`AETHER_DATA_TOKEN`. An agent that goes wrong cannot rewrite or delete its own history here.

## Layout

| Path | Content |
| --- | --- |
| `lab-ledger/` | The lab's evidence chain (`evidence.jsonl`), `status.json`, `tasks.json` (the task contract the projects read from `https://raw.githubusercontent.com/ecooorg/Aether_Lab/main/data/lab-ledger/`), `compare*.json`, `REPORT.md`, `checkpoints/`, `experiments/`, accepted `candidates/`. Former branch `lab-ledger`. |
| `ace-history/` | Change journal of the ACE state (`world_model.json`, `skills/`): `diffs/<seq>-<run>.json.xz` (what one experiment changed, about 1 KB), `snapshots/<seq>.json.xz` (first, then weekly), `INDEX.tsv`, `SNAPSHOTS.tsv`. `ops/data-archive/state_history.py rebuild --seq N` restores the state after any experiment. Written by `ace_finalize_ledger.yml`; never pruned. |
| `ace-ledger/` | ACE learning state, written only by `ace_finalize_ledger.yml`. Former branch `ace-ledger`. |
| `logs/<repo>/workflow-logs/` | Workflow logs of the three repositories (`archive_workflow_logs.yml`): failed runs in full (7 days), others for 2 days, then the index line only. Former branches `workflow-logs`. |
| `evolution/genesis/` | The Genesis Stage B shadow population (`archive/<task>.json`, `generations.jsonl`, `ARTIFACT.json`), unpacked from the newest `genesis-population` artifact by every archive run; the Git history of this folder holds every generation. Former branch `genesis-evolution` of Aether_Genesis. |
| `archive/` | `README.md` only; the archives of Evolution_Lab and Cognitive_Lab were removed on 2026-12-19 (size budget). |
| `branches/<repo>/<branch>/` | Copies of former branches as they were when they were retired (and of any stray branch; disposable `aether-test-evolution/*` and `aether-drill/*` branches are never copied). Data branches: file snapshot. Code branches (`CODE_BRANCHES` in `ops/data-archive/archive_data.py`): `git am` patch series against `merge_base_with_main`. `BRANCH.json` names the head commit. |
| `slices/<repo>/<family>/<file>/<day>.xz` | Daily xz slices of cumulative run files (see Size budget). |
| `artifacts/objects/<sha[:2]>/<sha>` | Other workflow-run artifacts, stored once per content hash. |
| `artifacts/<repo>/<workflow>/<run_id>/<artifact>.json` | One manifest per artifact: run, commit, dates, object hash. |
| `MANIFEST.json` | File, byte and `.jsonl` row counts per group plus a hash of the file listing, rewritten by every archive run. Verify a copy or a restore with `python ops/data-archive/manifest.py --root data --out data/MANIFEST.json --check`. The private `Aether-data` has the same file at its root (`--depth 1`). |
| `artifacts/index.json` | Ids already copied; the job continues from here (400 artifacts per run). |

Sensitive data (the Aether chat) is not here: it goes to the private `ecooorg/Aether-data`
(`chat/messages.jsonl`, merged by `ops/data-archive/merge_chat.py`).

## Restore

- A store needs nothing: it is part of `main`.
- A former data branch: copy `branches/<repo>/<branch>/` (without `BRANCH.json`) into an empty branch and commit.
- A code branch: check out `merge_base_with_main` from `BRANCH.json`, then `git am branches/<repo>/<branch>/*.patch`.
- An artifact: read its manifest, unzip `artifacts/objects/<sha[:2]>/<sha>`.
