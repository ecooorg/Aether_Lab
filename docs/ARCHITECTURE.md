# Architecture

## Why one shared lab

Two labs with different tasks and judges cannot compare architectures: in the C5.0 cycle Aether_Reverse evolves a TypeScript file and Aether_Genesis a one-line integer function, so only flow statistics are comparable. Here both projects solve the same tasks under the same evaluator.

## Trust zones

| Zone | Owns | Never does |
|---|---|---|
| Project (Reverse, Genesis) | its generator, its architecture, its promotion gates | write to the lab ledger directly |
| Lab intake (`submission.py`) | contract validation, trust policy | execute code |
| Lab execution (`isolation.py`, child) | run an allowed candidate with rlimits and no credentials | see the reference or the ledger |
| Lab judge (`evaluate.py`, `benchmark.py`) | parent-side correctness against an independent reference, acceptance rule | trust the child's correctness claim |
| Evidence (`evidence.py`) | append-only hash-chained `lab-evidence@1` | rewrite or delete records |

## Data flow

project → `lab-submission@1` (project, commit, task, source, generator kind, parent digest) → trust policy → AST policy → isolated run on hidden fixtures → parent verifies with the reference → isolated paired benchmark → acceptance rule → `lab-evidence@1` record (task digest, candidate digest, project commit, generator, evaluator version, verdict, reasons, novel) → back to the project as evidence.

## Generator kinds

`model` (LLM-written), `deterministic_mutation`, `search` (enumerative or learned search, e.g. ACE), `reference` (lab-owned known solutions). The kind decides whether the lab may execute the candidate for a given project (`config/projects.json`).

## Inert files

`cognitive/.github/workflows/` are Cognitive_Lab's workflows kept with its history; GitHub runs only root workflows, so they are inert. The ACE loop runs from the root copies (`.github/workflows/ace_*.yml`).

## Known limits

- Timing (0.7.0) is taken by the parent from outside two persistent processes: a trusted one that runs only the baseline (and the control) and the candidate one; the measured round-trip overhead is subtracted. A candidate process can only make itself look slower.
- rlimits and a stripped environment are not containment for hostile code.
- Hidden inputs are drawn from a seed equal to the evaluating workflow run id: unknown before evaluation, recorded afterwards so every verdict can be replayed. The repository is public, so input distributions are known; only the concrete cases are not.
- Task families: `speed` (eight list tasks, beat a working baseline) and `solve` (six tasks that need state, memory or planning, judged on correctness). Neither family measures motivation, initiative or a self-model; those need probes the projects do not expose yet (L5b).
