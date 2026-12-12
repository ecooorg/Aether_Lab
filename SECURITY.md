# Security

## Threat model

ACE executes programs that it generated itself. The risks are: a generated or tampered skill that escapes its limits, forged
evidence in the ledger, a workflow that gives an experiment more power than it needs, and secrets leaking into artifacts.

## Controls

- **No general code execution.** Candidates are s-expressions in a typed DSL with a fixed operation set, evaluated by a
  deterministic interpreter. There is no `eval`, `exec`, import, file, network or process access. Limits: text 2000 chars, 64
  nodes, depth 24, integer range, list length, and a step meter that raises `ResourceError` instead of hanging.
- **Evidence is recomputed, not trusted.** `apply_delta` re-verifies every skill with a trusted policy on its own holdout. A
  weaker policy, a changed program with old evidence, a forged digest, a stale ledger head, a repeated run id or an unexpected file
  in the delta is refused and the ledger stays unchanged.
- **Tamper evidence.** The ledger is hash-chained; `verify_chain` reports edited entries, broken links, gaps and a wrong head.
- **Least privilege in CI.** Only `ace_finalize_ledger.yml` (and compaction) have `contents: write`. Experiments run with
  read-only permissions on a ledger copy without `.git`. Actions are pinned to commit SHAs. The finalizer runs trusted code from
  `main` and checks that the artifact came from `ace_experiment.yml` on `main` via `workflow_dispatch`.
- **No credentials needed.** The learning and evaluation loop uses none; tests enforce it.

## Known limits (honest list)

- The DSL guards limit time and size by step counting inside Python; they are not an OS-level sandbox. Because the DSL cannot reach
  anything outside its own values, this is adequate for ACE-0, but any move to a richer language needs a process sandbox first.
- The workflows have been written and statically checked but have not yet run on GitHub.
- The trusted policy lives in code; changing it is a code review matter.

## Reporting

Open a private security advisory on the repository or contact the owner. Do not put secrets or exploit details in public issues.
