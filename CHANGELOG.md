## 0.14.34 — Synchronize workflow log archiver copy

Updated the root Actions log archiver to match the tested cognitive implementation, including robust handling of expired or unavailable log archives. Retention tiers and archive destinations are unchanged.

## 0.14.33 — Repair ACE package version synchronization checks

Aligned ACE's version carrier matcher and regression test with the existing package metadata README heading. Updated ACE and Lab patch versions; evaluator neutrality and execution/promotion gates are unchanged.

## 0.14.32 — Consolidate Lab and ACE documentation authority

Made root `NEXT.md` the sole Lab execution queue and removed the contradictory `docs/PLAN.md` instruction. Migrated ACE's open research requirements into a dedicated local backlog, archived the superseded ACE roadmap and original proposal in private Aether-data, retained the package README and technical contracts, and made `docs/CONTINUITY.md` the sole detailed 72-hour qualification contract. No evaluator, execution or promotion authority changed.

## 0.14.31 — Verify the shared AI-only documentation contract

Extended the Shared Core integrity checker to hash-verify the AI-only development and documentation contract separately. The canonical Aether document mirror and Lab execution queue remain unchanged; no evaluator or promotion authority changed.

## 0.14.30 — Adopt canonical Aether publication source

Updated Shared Core to v8 and synchronized the shared self-improvement documentation from the canonical Aether source. The Lab NEXT queue remains local and neutral; no evaluator, execution or promotion authority changed.

## 0.14.29 — Align local execution queue with ecosystem roadmap

Replaced the duplicated cross-project owner checklist with a Lab-specific queue using the shared ten-section structure. Preserved whole-agent evaluation, routing/role verification, receiver validation, evidence traceability, Arena continuity, safety limits and exact-SHA evidence. No evaluation or promotion authority changed.

## 0.14.28 — Publish complete whole-agent report metadata

Added pinned baseline, methodology version, evaluation date, overall composite score, overall pass rate and Wilson confidence interval to whole-agent reports. Mixed baselines are rejected, and incomplete 20-category coverage cannot produce an overall score. ECI remains separately calibration-gated.

## 0.14.27 — Remove duplicate public-suite regression tests

Removed duplicated static-suite loader and prompt-tampering tests introduced during suite integration. The retained tests continue to validate all 20 categories and reject digest tampering.

## 0.14.26 — Import JSON for static suite tamper regression

Added the missing standard-library JSON import used by the pinned-suite tamper test. No runtime evaluation behavior changed.

## 0.14.25 — Add pinned 20-capability public benchmark suite

Added a versioned public task suite covering all 20 whole-agent capability categories, with per-prompt SHA-256 binding, common controls, negative cases, scoring criteria and expected outcomes. Added a loader that fails closed on malformed schema, missing categories, duplicate IDs or prompt tampering. No ECI calibration or agent-promotion authority is added.

## 0.14.24 — Align calibrated ECI test expectation and agent review version

Corrected the expected ECI from 90.0 to 96.4 to reflect the declared result/process composite plus explicit cost-efficiency and stability category scoring. Updated the AGENTS.md reviewed release marker. Calibration remains gated by five observations per category and an independent digest-validated artifact.

## 0.14.23 — Correct canonical test import order

Corrected the whole-agent capability test's canonical digest import ordering to satisfy Lab Ruff policy; no evaluation or trust behavior changed.

## 0.14.22 — Bind paired comparisons to the same evaluator and tool policy

Require identical evaluator identity/revision and tool-policy digest across paired agent runs. Generate the ECI calibration fixture from its canonical digest and test tamper detection. No Lab promotion authority is added.

## 0.14.21 — Require minimum category samples for calibrated ECI

Require at least five independent observations per capability category and 100 calibration-validation samples before ECI can be emitted. Reject duplicate calibration weights and same-agent comparisons. The evaluator remains descriptive and cannot promote agents.

## 0.14.20 — Harden whole-agent capability evidence and calibration

Bound reports to every observation digest, require identical suite/evaluator/tool policy and resource budgets in paired comparisons, and validate the ECI calibration digest itself. Cost efficiency and stability receive explicit process-aware scoring. ECI remains unavailable without a valid independent calibration artifact; Lab has no promotion authority.

## 0.14.19 — Add whole-agent capability evaluation contracts

Added a neutral 20-capability benchmark and provenance schema, process-plus-result scoring, Wilson confidence intervals, paired agent comparisons, and an ECI that remains unavailable without an independently validated calibration artifact. The Lab still has no promotion authority.

## 0.14.18 — Record receipt-continuity CI and phase-0 evidence

The read-only cross-agent receipt verifier and its regression suite passed Lab CI run 51118372157 on SHA 3d9f6b51117412940886b8bc8b4d5375bf749a19. Arena phase-0 continuity run 51117067400 on SHA 9a146e8479d1c9342b3f01c10d046a9862df9946 emitted a green hash-only report for both receivers. A fresh accepted round and both-direction post-check remain separate acceptance gates.

## 0.14.17 — Align private-store documentation test with migrated readers

Replaced the stale assertion that required the retired public Lab ledger URL to remain documented with assertions for the mounted private ledger path, authenticated read-only checkout and absence of a public raw-URL fallback. The 0.14.16 run had 221 passing tests and this single stale-documentation assertion failure; no runtime defect was found.

## 0.14.16 — Use Ruff's canonical UTC timestamp API

Updated the receipt-continuity report timestamp to Python's `datetime.UTC` constant to satisfy the repository's Ruff rules. No verification behavior or workflow authority changed; the Arena workflow step label was updated to rerun the monitor on this release.

## 0.14.15 — Correct receipt monitor lint and retrigger Arena verification

Split two overlong expressions flagged by Ruff without changing receipt verification behavior. The Arena workflow step label was updated to rerun the phase-0 continuity check on this release. The private result writer remains isolated in `aether-data-write`; the monitor checkout remains read-only.

## 0.14.14 — Separate read-only continuity checkout from private evidence writer

Kept the Arena continuity monitor's sparse Aether-data checkout read-only and moved the existing result writer to a separate checkout directory, avoiding a destination collision without persisting read credentials. The prior phase-0 run emitted a green hash-only continuity report; its later result-write step failed on the duplicate directory. No private content was published.

## 0.14.13 — Independent cross-agent receipt continuity verifier

Added a read-only verifier for both receiver manifests, current tree digests, APPLIED receipt chains, private Lab result/patch hashes, evaluator provenance and canonical independent post-check hashes. The Lab Arena workflow runs it before evaluation and retains a hash-only report. Legacy non-applied rounds are reported; any unverified applied mutation fails closed. No project target or promotion state is modified.

# Changelog

## 0.14.12 — Add Owner-plan execution checklist

Added the repository-local NEXT.md execution ledger mapped to the Owner's complete Aether Self-Improvement System plan. Preserved docs/PLAN.md as intentionally absent; no runtime behavior or evaluator authority changed.


## 0.14.11 — Digest-bound cross-arena receipts

Added exact evaluator revision/version provenance to Arena and post-check reports; excluded `APPLIED.json` from the shared target-tree digest; bound receiver receipts to Lab result and patch hashes, baseline/result tree digests, and an independently evaluated post-check. The continuity monitor now verifies these bindings before GREEN. Self-evolution remains disabled.


## 0.14.10 — Unified 500 MiB Aether-data capacity

Aligned the Arena result writer, size-limit fallback, configured data-repository ceiling and private store-write guard at 500 MiB. Updated the Arena twin paths to `arena_target/` and added regression checks. No data was pruned; the evaluator remains neutral.


## 0.14.9 — 500 MiB private store ceiling

Raised the fail-closed projected Aether-data source-payload ceiling for Lab store writes from 200 MiB to the Owner-approved 500 MiB. No data was pruned and the optimistic concurrency check remains unchanged.


## 0.14.8 — Canonical Arena target and receipt paths

- Aligned Lab Arena sparse checkouts and evaluator inputs with the agents' canonical `arena_target/` directory.
- Aligned continuity receipt lookup and reported target identity with `arena_target/APPLIED.json`.
- Updated contract documentation and regression assertions. This path fix does not claim successful cross-evolution or 72-hour qualification.


## 0.14.6 — Current Lab documentation map

- Registered the Lab-specific architecture and neutral evaluation references in docs/INDEX.md.
- Identified historical phase plans and dated findings as private Aether-data archive material, not current instructions.

## 0.14.5 — Archive superseded Lab plans

- Moved stale Lab plans and historical findings out of active documentation and into private Aether-data. No runtime behavior changed.

## 0.14.4 — Four-repository self-improvement documentation contract

- Mirrored the normative self-improvement specification, specialized documents, requirements registry, 17-row traceability matrix and synchronization manifest across Genesis, Reverse, Lab and private Aether-data.
- Added a local documentation integrity test. The Lab remains a neutral evaluator and gains no promotion authority.


## 0.14.3 — Preserve Arena rounds with no accepted patches

- Guard empty patch directories before copying artifacts to Aether-data. A round with no accepted patches now still stores its evaluation results instead of failing during the optional patch-copy step.
- Added a regression check for both empty-input and empty-output patch-copy guards.

## 0.14.2 — Manual strategic evolution injection protocol

- Added a manual, model-assisted process for preparing default 100-item strategic injection packages, with evidence-backed specifications, diversity and quality review, independent execution/evaluation, provenance, and learning from measured outcomes. No schedule or automated trigger is introduced.


## 0.14.1 — Token audit of all workflows

- Every `secrets.*` reference in the four Aether repositories was checked. Lab: `lab-session.yml` pulled project submissions with `ECOOORG_DATA_TOKEN`, which is the Aether-data token and has no Actions read on the project repositories; it now uses `ECOOORG_READ_TOKEN`. `retire-branches.yml` deletes branches in project repositories and now uses `ECOOORG_CODE_TOKEN`. Genesis: `COGNITIVE_LAB_READ_TOKEN` (old name) became `ECOOORG_READ_TOKEN`. Reverse and Aether-data had no old names.

## 0.14.0 — Self-repair: task supply, parking, hourly selfheal

- Owner request 2026-12-20: the lab must run 72 hours with nobody touching it. `polygon/generated.py`: 36 generated families (6 operations x 6 predicates, 144 levels) as pure data; `config/curriculum.json` says how many are active (0 at start). `polygon/refill.py`: when a participant has fewer than 6 unsolved open tasks the active count grows by 3 (logged, tested).
- The lab generator parks a task that was rejected 6 times over at least 60 minutes with no acceptance: it is skipped for 24 hours and the session moves to other tasks (`parked_tasks`, `propose.task_table`). Participants choose their own tasks in their own repositories.
- New workflow `lab-selfheal.yml` (hourly): refill, one rerun of failed core runs, and a lint autofix (`ruff format`, `ruff check --fix`) committed to main only when Lab CI is red and the full suite is green afterwards. Tests, trust policy and autonomy are never touched. Health check watches it (150 min).
- `squash-history.yml` pushes with `ECOOORG_CODE_TOKEN` (the data token cannot write this repository: run 2026-12-20 14:48Z ended with 403 after filtering).

## 0.13.8 — Four more curriculum families (the lab ran dry again)

- Genesis had solved all 46 solve tasks (no judged record for 22 hours, Flow alert 2026-12-20; its search is exhausted, solve novelty counts once per project). Added four families of four levels: `longest_sum_at_most`, `widest_rise`, `triples_summing`, `local_peaks` (56 ladder levels, 42 locked at start). Level n+1 still opens after any non-control acceptance on level n, so tasks keep appearing as the participants progress. No trust-policy change: nothing here widens execution of model-generated code.

## 0.13.7 — Collected data moves to Aether-data

- Owner decision 2026-12-20: the Aether repositories stay light, everything no running process reads goes to the private `ecooorg/Aether-data`. Moved and verified by file count (15225 artifact files, 6189 logs, 14 slices, branch copies): `data/artifacts`, `data/logs`, `data/slices`, `data/branches`. `data-archive.yml` and `archive_workflow_logs.yml` now check out Aether-data and write there (scripts unchanged: `--root store/` with `store/data` linked to the checkout); the chat job runs after the archive pass and also writes the Aether-data manifest. Kept here: `lab-ledger`, `ace-ledger`, `ace-history`, `evolution/genesis`.
- Growth cause found: the archiver re-copied the whole dependabot branch hourly (227 MB, with a nested copy of `data/`; about 25 MB of new git objects per day). Bot branches (`dependabot/`) are now skipped (test `test_archive_scope.py`). Health check: the `data/logs` branch rule is replaced by liveness rules for `Archive workflow logs` and `Data archive`.
- Not moved: ACE stores (live), Reverse `memory.db` (lives in Aether_Reverse).

## 0.13.6 — Token secret renamed

- Workflows `lab-session`, `archive_workflow_logs`, `retire-branches`, `squash-history` and `ops/data-archive/archive_data.py` read `ECOOORG_DATA_TOKEN` (owner renamed `AETHER_DATA_TOKEN`, 2026-12-20). The archive run of 12:47Z failed because the old secret no longer existed.

## 0.13.5 — Lint fixes in the arena code

- Fixed the 19 ruff errors (E501 line length, B905 `zip` without `strict`) in `ops/arena/`, `ops/pull_submissions.py` and `tests/test_arena.py` that kept Lab CI red. No behaviour change; the two `zip` calls now require equal lengths. 144 tests pass.

## 0.13.4 — Diff journal of the ACE state

- Owner decision 2026-12-19: keep the differences, not copies. `ops/data-archive/state_history.py` records what each experiment changed in the ACE state (`world_model.json`, `skills/`) as a leaf-level JSON diff (set / delete paths) in `data/ace-history/diffs/`, with a snapshot at the start and once per ISO week; `rebuild` restores the state after any recorded experiment. Measured on two consecutive real states: 188 changed leaves, 1.06 KB xz per experiment against 554 KB xz for a full copy (13 MB raw). `ace_finalize_ledger.yml` writes it after every recorded experiment (store `ace-history`); the journal is never pruned.
- Genesis keeps the program of every improvement in `generations.jsonl` (Aether_Genesis), so the population history is complete too.

## 0.13.3 — Size budget: artifacts were 2.4 GB

- `data/artifacts/objects` held 2.4 GB on 2026-12-19 (ZIP of main 260 MB, budget 100 MB): every ACE experiment artifact carries the whole ACE state (`world_model.json`, 13 MB, which `data/ace-ledger` already holds; 2.2 GB of copies) and every Stage A matrix run ~200 per-seed files (200 MB). `slices.dropped()` now skips these copies, cumulative Genesis state and any single file over 1 MB (hash and size stay in the manifest; long lists of skipped files are folded into one line); `compact_legacy.py` applied it to the existing store.
- `prune.py` thins run artifacts by age (all runs of the last 3 days, then the newest run of a family per kept day, weekly to 38 days, monthly beyond; manifests stay) and now also prunes the compact log files (`.summary.gz`, `.header.gz`, whose names it did not match). It reports the packed size of `data/` and warns above 80 MB.
- Result: `data/` 2.6 GB → 106 MB on disk, 44 MB packed; ZIP of main 52 MB. The squash of the `data/` history follows.

## 0.13.2 — Fix: cognitive copy of the health check

- `cognitive/scripts/health_check.py` is again byte-identical to `scripts/health_check.py` (the 0.13.1 change had not been mirrored, Lab CI was red).

## 0.13.1 — Health check ignores dead Dependabot scans

- `scripts/health_check.py` skips `Graph Update:` runs of copied data folders (`/data/...`): those folders were removed by the size budget, so the runs can never turn green.

## 0.13.0 — Size budget: slices, 100 MB (owner decision 2026-12-19)

- The whole repository stays under 100 MB (Core v5 C2 exception). `slices.py`: cumulative run files (agent `memory.db`, trial state) are kept as one xz slice per finished day, thinned by tiers, 40 MB budget. `prune.py` (every archive run): failed-run logs 7 days, others 2 days, `_index` lines kept. `squash-history.yml` (weekly) drops the Git history of `data/`. `compact_legacy.py` converted the old data once: 2.6 GB became about 60 MB; duplicate branch copies, disposable-branch snapshots and the retired labs' archives were removed.

## 0.12.3 — Shared Core v4; data branches retired

- Shared Core v4: rulesets protect only `main`; a former data branch is deleted only at its verified copied commit. `retire-branches.yml` deleted `lab-ledger`, `ace-ledger`, `workflow-logs`, `archive` here, `workflow-logs`, `lab-submissions`, `aether-evolution-lineage` in Aether_Reverse, `genesis-evolution`, `lab-submissions` in Aether_Genesis and `archive` in JobSprache (all at the copied commits).

## 0.12.2 — Retire copied branches

- `retire-branches.yml` (manual, AETHER_DATA_TOKEN): deletes former data branches after their copy to main, only when each still points at the commit that was copied; a moved branch is kept and reported.

## 0.12.1 — Genesis population in data/evolution/genesis

- `ops/data-archive/population.py` (step of `data-archive.yml`) unpacks the newest `genesis-population` artifact of Aether_Genesis into `data/evolution/genesis/`; seeded from the former branch `genesis-evolution` (head `3a043948`). Genesis falls back to this copy when no artifact is left.

## 0.12.0 — main is the only permanent branch (Core C2, owner decision 2026-12-19)

- Data branches replaced by stores, folders of `main`: `data/lab-ledger/`, `data/ace-ledger/`, `data/logs/<repository>/`, `data/archive/` (former branches, copied at their current heads). `ops/store.py` gives workflows get / change / put on a store; `put` never overwrites a store that changed after `get` (the re-chain loops get again). Intake, session, checkpoint, flow guard, ACE A/B, ACE experiment / finalize / conductor / watchdog and the health check use it.
- Project submissions: `ops/pull_submissions.py` downloads the `lab-submissions` artifacts of each project's submission workflow (`intake_workflow` in `config/projects.json`) instead of cloning `lab-submissions` branches; the data archive keeps the artifacts permanently.
- Workflow logs of all three repositories are archived here (`archive_workflow_logs.yml`, AETHER_DATA_TOKEN read): failed runs in full without timestamps, successful runs as a summary, cancelled and skipped runs as a header naming the replacing run, without download (Core C2).
- Lab jobs check out `main` without `data/` (sparse, blobless). The data archive no longer copies disposable `aether-test-evolution/*` and `aether-drill/*` branches. Shared Core v3 in AGENTS.md; the chat writer validates the Aether-data archive before pushing.

## 0.11.17 — Data manifest

- `ops/data-archive/manifest.py` writes `data/MANIFEST.json` (files, bytes and `.jsonl` rows per group, hash of the file listing) in every archive run and verifies a tree with `--check`. The chat job writes the same manifest at the root of the private `Aether-data`. Tests in `tests/test_data_manifest.py`. `data/README.md` no longer mentions copies of secrets.

## 0.11.16 — AGENTS.md: Shared Core v2

- Shared Core v2 (security limit in precedence, data held in full in private data repositories, Releases are not main, no retention periods, one commit per logical change). Rule 7 no longer limits the no-delete rule to an experiment period, and commits are one per logical change.

## 0.11.15 — AGENTS.md: Shared Core v1 plus project rules

- `AGENTS.md` now starts with Rule 0, a start-here paragraph and the Shared Core v1 used identically in all ecooorg repositories (precedence, data in GitHub, Actions minutes, safety, honesty, working with the owner, delivery), followed by the lab's project rules, which keep all previous content (mission, seven non-negotiable rules, working rules, map).
- `.github/scripts/agents-core-check.mjs` verifies the Core by hash; the Lab CI runs it before ruff.

## 0.11.14 — Data archive (Owner rule 1)

- `.github/workflows/data-archive.yml` (hourly at :33 via the scheduler worker) copies every non-main branch of the three repositories into `data/branches/` and run artifacts into `data/artifacts/` (content-addressed, 400 per run, resumable); the `chat` job exports the Aether chat through OIDC into the private `ecooorg/Aether-data`. Downloads go through `gh` (the token is dropped on the blob-storage redirect); code branches use shallow clones.
- Chat export commits to `ecooorg/Aether-data` carry `[skip ci]` (private repository, billable minutes).
- `data/README.md`: layout and restore; `data/` is excluded from ruff and pytest (archived candidates and branch copies are data, not lab code). The lab pulls; the self-modifying agents get no write access to the archive.

## 0.11.13 — Four new curriculum families; scheduler backstop for the Genesis shadow chain

- The lab had run dry: Genesis had solved all 38 open tasks (all 24 generated levels) and submitted nothing for five hours, which tripped the flow guard. `polygon/curriculum.py` adds `zigzag`, `drops_by`, `balanced_mod` and `distinct_windows` (4 levels each, 16 tasks; alternating DP, pair counting, prefix balances, sliding windows). Level 0 of each opens at once. Noted in the c6.1 cycle note.
- `ops/ecooorg-scheduler/worker.js` dispatches Aether_Genesis `stage-b-shadow.yml` at :12 and :42 as a backstop of its self-chain (deployed).

## 0.11.12 — Cycle windows by count, not by date

- Owner decision 2026-12-18: a cycle may end by count (`end_after_judged: {project, count}`) instead of a date. `polygon/compare.py` resolves the end to the N-th judged participant record of that project since `start` and writes `complete` into `compare-<cycle>.json`; `flowguard` treats such a cycle as active until it is complete. c6.1 now ends after 294 judged Reverse attempts, as many as c6.0 had (amended before any c6.1 analysis).
- The publish job of `lab-session.yml` opens one issue "Lab cycle <name> complete" mentioning the owner as soon as a count-based cycle is complete.

## 0.11.11 — Schema library synced with Genesis; c6.1 amended before its start

- `polygon/schema_programs.py` re-synced with Aether_Genesis 99c564c: constants stated in a task's public description join the parameter range, new "rises/falls by at least m" predicates and a subarray-sum schema; programs using a stated constant go first. `schema_bridge.consistent` also checks declared properties on 40 seeded random inputs.
- `config/cycles.json` c6.1 amended at 13:36Z, before the window starts: Genesis is no longer an unchanged control (its schema search changed the same day at the owner's request).

## 0.11.10 — Program-schema search as a lab generator; C6 windows for live initiative

- `polygon/schema_bridge.py` runs Genesis's program-schema search (library copied to `polygon/schema_programs.py` from Aether_Genesis `scripts/lab_programs.py`) as the research generator `lab-schema-search` of project `lab`: up to 6 candidates per session, round robin over open tasks, only programs that pass the task policy, every public example, every declared property and `[]`/`[0]`, never a structure already judged for that task. Checks run on trusted closures, never on the generated text. Wired into the `collect` job of `lab-session.yml` next to ACE; `compare.json` reports it per generator beside Reverse (research generators are never ranked). Local trial against the current ledger: 2 of 6 accepted and novel (`kth_distinct_l0`, `max_subarray_sum`).
- `config/cycles.json`: pre-registered windows `c6.0` (48 h before Aether_Reverse 4.105 wired motivation and goals into its live loop) and `c6.1` (48 h from 2026-12-18 14:00Z) with criteria and questions: does Reverse's novel rate or task spread change, how does `lab-schema-search` compare with Reverse, and does Genesis stay inside its c6.0 interval as a control.

## 0.11.9 — DSL interpreter checks input length before copying

- `cognitive/ace/program_learning/dsl/interpreter.py` rejects a list input longer than `max_input_len` (and `MAX_LIST`) before walking and copying it; it used to copy first (external audit 2026-12-18, AL-01). Test in `cognitive/tests/security/test_dsl_hostile.py`.

## 0.11.8 — External starts recognised by who started them; no watchdog loop

- 0.11.5 marked scheduler starts with a custom run name, but the health check matches runs by that name, so "Lab session" and "ACE Watchdog" looked stale (ACE Watchdog alert at 10:42). The run name is the workflow name again; an external start is recognised as a `workflow_dispatch` that `github-actions[bot]` did not trigger.
- `ace_conductor.yml` no longer arms a watchdog while the scheduler starts it: without the 20-minute wait, watchdog -> conductor -> new watchdog looped (10 runs between 10:01 and 10:04). The conductor starts the health check after 170 instead of 50 minutes (3-hourly checks).

## 0.11.7 — Scheduler source in the repository

- `ops/ecooorg-scheduler/` holds the reviewed source of the Cloudflare worker that dispatches the Aether chains, Reverse pulse, attempts and health checks, and the JobSprache monitor.

## 0.11.6 — One commit per session; speed-task syntax states its refusals

- Every job of `lab-session.yml` checks out `github.sha` instead of `main`. A push during a session used to mix versions: 19 evidence records carry a `lab_sha` whose evaluator version differs (for example `3cfb34f` = 0.11.4 evaluated by 0.11.5).
- `tasks.json` speed-task `syntax` now also names what is refused (`in`, unary and arithmetic operators, `pass`, comprehensions …); about 50 candidates had been rejected for those. The policy itself is unchanged.

## 0.11.5 — Sessions start from an external scheduler instead of idling for their slot

- `lab-session.yml` and `ace_watchdog.yml` accept `trigger=external` (hourly / every 30 minutes from the Cloudflare worker `ecooorg-scheduler`); while such runs exist the self-chain and the 20-minute watchdog sleep stop. An external session first asks the conductor and cancels itself when the stop rules refuse it. Health check, log archive and flow guard backstops run every 3 hours (thresholds adjusted); pip is cached in Lab CI.

## 0.11.4 — Actions-minutes economy rules, direct-to-main rule

- `AGENTS.md` now starts with the owner's rule that assistants change `main` directly and carries the binding Actions-minutes economy rules (owner, 2026-12-18). Lab CI cancels runs superseded by a newer push on the same ref. No test or gate changed.

## 0.11.3 — Two harder task families for C5.2

- C5.1 left 21 of 22 solve tasks solved by every generator and the novel rate falling (Reverse 16, 10, 5 novel a day; Genesis no new submission since 2026-12-16). Two families with four levels each are added: `lis_gap` (longest subsequence rising by at least d, needs dynamic programming) and `subarrays_to` (contiguous subarrays with a given sum). Level 0 of each opens at once; existing task digests are unchanged. Solve tasks: 6 fixed + 24 generated.

## 0.11.2 — Health check no longer expects Lab CI to run on a schedule

- Lab CI runs only on pushes to `main`, so after a quiet day the hourly health check reported "alive: Lab CI" as a problem (issue 15 and 43 red health runs since 2026-12-16). The liveness rule is removed; a red Lab CI is still caught by the `red:` check.

## 0.11.1 — Old-lab archives moved to branch `archive`

- The owner placed archives of every branch of Evolution_Lab and Cognitive_Lab in `archive/` (53 MB). Each was checked against its branch head: every file present and byte-identical. They now live on the new branch `archive` with a README and `SHA256SUMS` (verified after the push) and are removed from `main`, so checkouts of `main` by every workflow stay small. `archive/README.md` points there. Nothing was deleted from history.

## 0.11.0 — C5.1 safeguards: real flow, pre-registered validity, shared pre-filter data

- Flow guard (`polygon/flowguard.py`, `lab-flowguard.yml`, started by every session, cron backstop): during an active window each participant needs a judged record (lab verdict accepted or rejected) younger than 180 minutes and `compare-<cycle>.json` must exist; otherwise one owner issue stays open until the flow is back. A green run without records never counts (C5.0 lesson). The health check watches the guard's liveness.
- `config/cycles.json` pre-registers C5.1's data minimums (judged records in 18 of 24 hours, 100 judged attempts per participant) and its three questions before any analysis; `compare-<cycle>.json` reports `validity` and says `valid_for_ranking: false` when a participant misses a minimum.
- `tasks.json` (`lab-tasks@1`, additive) lists each task's metamorphic `properties` and gives speed tasks public `examples` (fixed small lists, never hidden inputs), so both participants can discard wrong candidates before submitting. Task digests are unchanged.

## 0.10.4 — C5.1 window

- `config/cycles.json` names comparison windows; `polygon.compare --cycles` writes `compare-<cycle>.json` with only the records inside each window (`--until` added beside `--since`). The session publishes them on `lab-ledger` with `compare.json`.
- C5.1 opens: 2026-12-15 15:42 UTC – 2026-12-16 15:42 UTC, both participants on the same lab tasks (`docs/PLAN.md`). C5.0 findings are in `docs/C5_0_FINDINGS.md`.

## 0.10.3 — ACE experiment input check runs before the checkout

- The first ACE experiment here failed at 15:55 UTC before doing anything: its input check ran before the checkout with the job's default working directory `cognitive/`, which did not exist yet. The check now runs in the workspace root; the check itself is unchanged.

## 0.10.2 — ACE loop moved here (plan L5b)

- Cognitive_Lab froze at 15:42 UTC with no ACE experiment in progress. Branch `ace-ledger` here is an exact copy of Cognitive_Lab's (`75925a2`, 1096 commits), and the ACE conductor is switched on (`cognitive/` 0.34.1). The health check now watches ACE Experiment, Finalize Ledger, Conductor and Watchdog and the freshness of `ace-ledger`, with the limits Cognitive_Lab used.

## 0.10.1 — Log archive started by the session

- The hourly cron of `archive_workflow_logs.yml` never fired in this repository; the archive ran only when the health check found `workflow-logs` older than 150 minutes and self-healed it, so the check went red every three to four hours (2026-12-15 06:42 and 10:42 UTC). The session's `next` job now starts the archive when its last run is older than 50 minutes, before it starts the health check. The health check's limits are unchanged.

## 0.10.0 — Plan X1: metamorphic checks, calibration per task class, signed checkpoints

- Metamorphic checks (`polygon/metamorphic.py`): tasks declare properties their contract implies — permutation (order-free tasks, `kth_distinct`, `pairs_summing`), duplication (`unique_sorted`, `count_distinct`, `dedupe_stable`, `kth_distinct`), reversal (`max_subarray_sum`, `window_max_sum`, `mod_run`). Shuffled, doubled or reversed copies of up to 24 hidden inputs run in the same isolated child; a candidate answering a copy differently from the original is rejected with the property named. A test checks every declared property against the reference, so a correct candidate cannot fail one; 63 stored accepted candidates still pass. Records list the properties in `fixtures.metamorphic`. Task digests and the acceptance rule are unchanged.
- `compare.json` (`lab-compare@4`) adds `calibration` per project: Brier, base rate and skill by task class (speed, fixed solve set, each ladder family) and by ladder level, for the project and each generator; `REPORT.md` shows it as a table.
- `lab-checkpoint.yml` (daily; the session starts it as a backstop): verifies the chain and that every earlier checkpoint's head is still the record at the same position, writes `checkpoints/<time>.json` (`lab-checkpoint@1`) on `lab-ledger` and signs it with an artifact attestation verified in the same run. The health check requires a successful checkpoint within 26 hours.

## 0.9.3 — Second review: counting, validation and storage defects

- Records published before 0.9.0 by reference generators still said `novel: true`; every reader (comparison, status, task table, strategy fitness) now counts a control as never novel (`evidence.counts_as_novel`). The ledger itself is not rewritten.
- `generator.cost` must hold finite non-negative values, `requests` and `tokens` integers; `prediction.p_accept` must be finite. An `Infinity` could pass parsing and break publication (`allow_nan=False`).
- The collector refuses files over 64 KiB before reading them; `provenance.file_sha256` means the digest of the received bytes in both intake paths; `store_sources` re-checks an already stored source and replaces it when its digest does not match.

## 0.9.2 — Stricter provenance, visible ACE failures, linted operations scripts

- Audit follow-up 2026-12-14. A participant's commit must be in the history of `main` of its repository (GitHub compare), not only exist; when GitHub cannot be asked the file is not taken and is retried next session, so nothing is evaluated unverified.
- Manual intake (`lab-intake.yml`) discards any provenance claimed in the submitted JSON and writes its own after the same verification (`polygon.collect verify-manual`).
- The ACE bridge no longer hides a failure: it runs as its own step, the participants' intake goes on, and the session is marked failed afterwards so the health check and the stop rules see it.
- CI lints `scripts/health_check.py` and `.github/scripts` with ACE's configuration (they are copies of `cognitive/`'s).
- Plan S1: a hardened sandbox is planned before any participant from outside ecooorg.

## 0.9.1 — MIT license; branches protected

- Owner decision 2026-12-14: MIT for the whole repository (root `LICENSE`, `pyproject.toml`), as for every ecooorg project repository; `cognitive/` was already MIT.
- The owner enabled ruleset `Lab` on `main`, `lab-ledger` and `workflow-logs`: no deletion and no force push (audit finding 4.3). Workflows still push fast-forward commits.

## 0.9.0 — External audit applied (archive/Aether_Lab_Audit.md)

- Roles: participants (Reverse, Genesis) are the only ones ranked; lab research generators (proposer, ACE) are reported apart; every `reference` candidate is a control that is never novel, never opens a ladder level and never ranks. Speed-task novelty is decided within a class. `compare.json` (`lab-compare@3`) and `REPORT.md` show classes, the participant list and a participant-only ranking.
- Intake: per project status (`branch_missing`, `no_new_submission`, `invalid_only`, `taken`) and reasons in `intake.json`; each submission is schema-checked and its commit verified in the declared repository before evaluation (a commit GitHub reports as missing is refused); provenance (repository, ref, verification, file digest) is recorded.
- ACE candidates carry the real lab commit instead of a placeholder SHA. Manual intake keeps accepted sources.
- Records carry the environment, the validation scope (sampled plus every list of length at most 3 over a small domain; "tested, not formally verified") and per-set benchmark medians, spreads and win rates.
- End-to-end test from a project branch to the report; ACE lint in CI; `docs/RESEARCH_PROTOCOL.md`; nested `cognitive/.github/workflows` documented as inert; the health check ignores the stale pre-0.1 workflow entry.

## 0.8.0 — The projects' own mechanisms, ACE's loop, a readable report

- Projects now bring their architectures, not thin adapters: Aether_Reverse 4.85 chooses tasks with its outcome predictor, forecasts with it, keeps Reflexion-style lessons from the judge and runs an independent critic pass; Aether_Genesis uses its M4 skill acquisition (declarative skills checked on public examples by its trusted interpreter) and M5 UCB budget allocation between strategies. Both chains no longer restart after a cancellation.
- ACE's experiment loop (conductor, experiment, finalize, watchdog) is ported to the repository root with `cognitive/` as working directory (ACE 0.34.0); it stays off until Cognitive_Lab freezes, then `ace-ledger` is seeded from there and the loop starts, so nothing runs twice and nothing learned is lost.
- `REPORT.md` on `lab-ledger` (`polygon/report.py`): projects, generators, novelty with intervals, cost, self-model and initiative probes, solved tasks, open ladder levels.

## 0.7.1 — Operations parity with the old labs

- Stop rules (`polygon/conductor.py`, keys `max_failure_streak` 3 and `max_sessions_per_24h` 60): the chain stops after three failed sessions in a row, waits a double gap at the daily limit, never forks; the watchdog asks the same rules before restarting.
- Hourly health check (from Cognitive_Lab): liveness of sessions and CI, freshness of `lab-ledger` and `workflow-logs`, the evidence hash chain; problems go to one `health` issue that mentions the owner. The session chain starts it when GitHub skips its cron.
- Workflow logs are archived hourly to branch `workflow-logs` and kept without a time limit (owner request 2026-12-13).
- Intake also publishes `tasks.json` and `compare.json`.

## 0.7.0 — Fair metrics, self-model and initiative probes, task ladders

- Novelty of speed tasks is decided on a structural digest (`normalize.py`: locals renamed, docstrings and layout dropped), so reformatting or renaming earns nothing; every record carries `structure_sha256`.
- Parent-side timing (`external_timing.py`): a trusted process runs only the baseline and control, the candidate runs in its own process, the parent times both from outside and subtracts the round-trip overhead.
- Submissions may carry `generator.cost` (requests, tokens, seconds) and `prediction.p_accept`. `compare.json` (`lab-compare@2`) adds cost, novel per 1000 tokens and per search hour, 95% Wilson intervals, a self-model probe (Brier skill against the generator's own base rate) and an initiative probe (choice gain against an even spread over the touched tasks).
- Task generator (`curriculum.py`): window max sum, k-th distinct value, pairs summing to a target, longest equal-remainder run; four levels each, a level opens after any acceptance on the previous one; `tasks.json` lists only open tasks.
- Niches (`niches.py`): parents and inspirations come from different structural niches; the prompt names the occupied ones.
- ACE: any DSL program translates into solve-policy Python; it now also solves `kth_distinct_l0`.
- Adapters: Aether_Reverse 4.83 and Aether_Genesis report cost and their own forecasts.
- 0.7.0 was first pushed with one stale assertion (the ACE test expected every task, not only open ones); fixed in the next commit, same version.

## 0.6.1 — Old labs freeze at the end of C5.0

- Owner decision 2026-12-14: Evolution_Lab (4.100) and Cognitive_Lab (0.33.10) run their remaining experiments back to back and stop starting new ones at 2026-12-15 15:42 UTC; plan entries O-3 and L6 updated. Documentation only.

## 0.6.0 — Phase L5: solve tasks, C5.1 comparison, ACE library A/B

- Task family `solve` (`polygon/solve_tasks.py`): max subarray sum, longest increasing run, longest increasing subsequence, bracket matching, run-length encoding, coin change. No working baseline is given; a candidate is accepted when it is correct on hidden inputs. Wider syntax policy (loops, arithmetic, comparisons, comprehensions; no imports, no dunder names, few builtins and methods). Novelty is the first acceptance per project, so renamed variants earn nothing. Speed-task digests are unchanged.
- Hidden inputs of every task are drawn per evaluation run (`LAB_FIXTURE_SEED` = run id) and the seed is recorded in each record.
- `compare.json` on `lab-ledger` (`polygon/compare.py`): per project, generator and task family, attempts, accepted, novel, novel per attempt, refused, failed and solved solve tasks; this is the C5.1 comparison.
- `ace-library-ab.yml`: ACE library A/B (none, raw, dedupe, cap200; five seeds) on `heldout_v1` with the Cognitive_Lab library snapshot, held-out skills and their dependants removed. ACE 0.33.9 reads its cap at call time for this.
- Exported tasks and the lab proposer describe solve tasks by rules and examples.

## 0.5.0 — Phase L4: ACE moves into the lab

- Cognitive_Lab (ACE 0.33.8, MIT) imported into `cognitive/` with its full history (51 commits, git subtree). Its tests run in lab CI from that folder; its workflows stay active in Cognitive_Lab until the freeze after C5.1, so no experiment runs twice.
- `polygon/ace_bridge.py`: each session ACE synthesizes the smallest DSL program fitting examples from the lab reference and translates it into policy-conforming Python when the program uses only `x`, `sort`, `unique` and `len`; other programs are reported, not forced. Today ACE solves `unique_sorted`, `dedupe_stable` and `count_distinct`; the other five tasks are outside its DSL. A candidate the judge has already seen is not resubmitted.

## 0.4.0 — Phase L3: both projects submit to the lab

- Pull model: the session's new `collect` job clones the public `lab-submissions` branch of each project read-only (no credentials in either direction), takes at most `intake_per_project` (6) new files per project by file digest (`intake.json` on `lab-ledger`) and evaluates them with the lab's own proposals. A file naming another project is ignored.
- `tasks.json` (`lab-tasks@1`) on `lab-ledger`: the task contract as data, so projects need no lab code.
- Adapters: Aether_Reverse 4.81 (`scripts/lab_submit.py`, Gemini plus judge feedback, kind `model`) and Aether_Genesis (`scripts/lab_submit.py`, deterministic call-chain search, kind `search`, nothing executed).
- Workflows moved to the Node 24 action pins already reviewed in Aether_Reverse.

## 0.3.0 — Phase L2: hourly proposer sessions

- `lab-session.yml`: propose (Gemini keys, no candidate execution) → evaluate (no secrets, read-only) → publish (re-chain, store accepted sources, append `sessions.jsonl`) → dispatch the next session one gap (60 min) after this slot. `lab-watchdog.yml` restarts a broken chain.
- `polygon/gemini.py`: keys `GEMINI_API_KEY` and `_1`…`_9`; the starting key rotates per request to spread quota; fallback to the second allowed model; sanitized errors.
- `polygon/strategy.py`: Thompson sampling over strategy genomes, fitness = novel accepted per attempt, 35% share cap after 100 trials.
- `polygon/propose.py`: saturated tasks (no novel acceptance in the last 12 executed records) are skipped; a known accepted solution is never sent to the benchmark; one repair request on a policy error.
- Evolution_Lab follow-ups LAB-N1 (dedupe before benchmark) and LAB-N2 (idle on saturation) are implemented here.

## 0.2.0 — Phase L1: intake and the lab-ledger branch

- `lab-intake.yml`: the evaluate job runs the candidate with a read-only token and no secrets and writes a fresh ledger; the publish job never runs candidate code, verifies that ledger and re-chains its records onto `lab-ledger` (`polygon/publish.py`), recomputing `novel` against the published state, with retries on concurrent pushes.
- `polygon/status.py`: `status.json` per project and task (attempts, accepted, novel, refused, failed).
- Reference submissions in `examples/` as pipeline smoke tests.
- Owner decisions O-1 to O-3 recorded in `docs/PLAN.md`; the hourly conductor moves to L2 because it needs a generator.

## 0.1.0 — Phase L0: neutral core

- Owner request 2026-12-14: one shared proving ground for Aether_Reverse and Aether_Genesis, with no copy of either project's code.
- Task registry with eight list tasks and lab-owned slow baselines, ported from Evolution_Lab 4.99; four tasks that were behavioural copies of `dedupe_stable` were dropped.
- `lab-submission@1` contract and per-project trust policy: Aether_Genesis model-generated candidates are refused until its Stage B GO.
- Isolation, paired interleaved benchmark (with the dense-set no-regression rule), parent-side correctness against an independent reference.
- `lab-evidence@1` hash-chained ledger; success counts only novel accepted candidates.
