# Comprehensive Audit of `ecooorg/Aether_Lab`

**Review mode:** Read-only --- repository contents and related GitHub
data were inspected without making changes.\
**Repository:** `https://github.com/ecooorg/Aether_Lab`\
**Objective:** Architectural, code-level, methodological, and CI/CD
review; identification of defects, limitations, risks, and opportunities
for improvement.\
**Important:** No files, branches, repository settings, issues, or
workflows were modified during this review.

------------------------------------------------------------------------

## 1. Executive Summary

`Aether_Lab` is a promising research and evaluation platform. It already
separates proposal generation, evaluation, evidence publication, and the
launch of subsequent sessions. It also includes evidence-tracking
mechanisms, resource limits, a dedicated Cognitive/ACE component, and
GitHub Actions automation.

The primary risk at this stage is not a lack of research algorithms. It
is the reliability of the experimental pipeline. The platform must be
able to answer a fundamental question with confidence:

**Did a particular participant or architecture actually improve relative
to another one under comparable conditions?**

Several aspects of intake, generator classification, provenance, and
experimental methodology could currently distort the answer.

### Key Findings

1.  External intake is configured for `Aether_Reverse` and
    `Aether_Genesis`, but the expected `lab-submissions` branches were
    absent in both repositories at the time of review. The external
    submission pipeline is therefore not yet complete.
2.  Internal generators and reference/control solutions are recorded
    alongside participants. This can contaminate the leaderboard,
    novelty calculations, and curriculum progression.
3.  Branch protection was disabled for `main`, `lab-ledger`, and
    `workflow-logs`.
4.  The `project_sha` validation checks the SHA format but does not
    establish that the commit belongs to the specified repository or is
    associated with the declared branch. The ACE bridge uses an all-zero
    placeholder SHA.
5.  The manual intake workflow does not pass `--sources`, so source code
    for accepted submissions may not be retained in the evidence
    artifacts.
6.  `choice_gain` and some benchmark metrics are useful research
    signals, but they do not yet provide strong evidence that one
    strategy outperforms another.
7.  Candidate isolation provides useful execution constraints, but it is
    not a hardened sandbox for hostile code.
8.  CI was green on the reviewed HEAD, but there are gaps in linting and
    test coverage for certain components.
9.  No explicit root-level license applicable to the entire repository
    was identified.
10. `Aether_Lab` is better understood as a new architectural direction
    and neutral research platform than as a literal, complete merger of
    the two previous repositories.

### Overall Recommendation

Stabilize experimental validity and reproducibility before expanding the
platform's research capabilities. Results produced in the lab should not
be promoted directly into production without a separate human or
production approval gate.

------------------------------------------------------------------------

## 2. Scope and Limitations of the Review

The review covered: - repository structure and key configuration
files; - the main modules under `polygon/` and `cognitive/`; - project
configuration and GitHub Actions workflows; - branches, CI statuses,
issues, and evidence-ledger artifacts; - selected documentation and
code-quality configuration.

At the time of review: - main HEAD: `409789d`; - version stated in the
documentation/package: `0.8.0`; - approximately 281 files in the
repository tree; - primary branches: `main`, `lab-ledger`, and
`workflow-logs`; - CI on the reviewed HEAD was successful.

**Limitations:** This was a detailed static and infrastructure review
based on the contents available through GitHub. It was not a formal
security audit, a complete local execution of all 281 files, or proof
that the repository is free of defects. GitHub state may have changed
since the review. Findings below describe the state available at the
time of inspection.

------------------------------------------------------------------------

## 3. Architecture and Repository Purpose

`Aether_Lab` is organized around a neutral research platform intended to
accept candidate submissions, evaluate them against tasks, preserve
evidence, and compare results.

Its main areas are:

-   `polygon/` --- evaluator, tasks, submission protocol, evidence,
    isolation, benchmarks, proposer, collection, publication, and
    comparison.
-   `cognitive/` --- the Cognitive Engine / ACE component, imported as a
    subtree while preserving the relevant history.
-   `.github/workflows/` --- automation for the research cycle.
-   `config/` --- project and experiment configuration.
-   Documentation --- `README`, `AGENTS`, `PLAN`, `ARCHITECTURE`,
    `CHANGELOG`, and ACE documentation.

### An Important Architectural Clarification

The new `Aether_Lab` does not appear to be a mechanical merger of all
the code from `Evolution_Lab` and `Cognitive_Lab`.

-   The Cognitive/ACE component has been brought into `cognitive/`.
-   Some Evolution Lab infrastructure and ideas have been reworked
    within `polygon/`.
-   The former `aether_lab` package from `Evolution_Lab` is not present
    here as a fully migrated package in its original form.

This is not necessarily a drawback. It may be a deliberate move toward a
more neutral evaluator and protocol. However, before archiving the old
repositories, it is important to verify separately which evolution
capabilities, data, documentation, and history were migrated and which
were intentionally left behind.

### Recommended Separation of Responsibilities

-   `Aether_Reverse` --- production system.
-   `Aether_Lab` --- research, experimentation, evaluation, and
    candidate preparation.
-   `Aether_Genesis` --- a separate participant/architecture, if that
    remains part of the current strategy.
-   The legacy `Evolution_Lab` and `Cognitive_Lab` repositories --- do
    not archive them until migration completeness and preservation of
    required capabilities have been verified.

------------------------------------------------------------------------

## 4. Critical and High-Priority Findings

### 4.1. External Intake for Reverse and Genesis Is Not Complete

**Priority: Critical for the stated goal of comparing participants.**

`config/projects.json` expects the following projects:

-   `ecooorg/Aether_Reverse`, branch `lab-submissions`;
-   `ecooorg/Aether_Genesis`, branch `lab-submissions`.

At the time of review, neither repository's branches API showed a
`lab-submissions` branch.

`polygon/collect.py` attempts to clone or retrieve these branches. If a
branch is missing, the collector reports that no branch exists yet
(`no branch yet`) and continues. The `taken` list in
`lab-ledger/intake.json` was empty. The evidence ledger contained
records, but `compare.json` showed only the `lab` project, not the
external Reverse and Genesis projects.

**Why this matters**

The platform may successfully run its own internal experiments and
produce reports while still failing to compare the intended external
participants. A successful workflow run does not, by itself, prove that
external intake works end to end.

**Recommended actions**

1.  Create and document the submission branch/protocol in each external
    repository.
2.  Add at least one minimal valid submission from each project.
3.  Add an integration test for the collector: branch found → submission
    retrieved → schema validated → evaluation completed → evidence
    published → project included in comparison.
4.  Distinguish the following outcomes in the final session status:
    -   `no submission`;
    -   `branch missing`;
    -   `invalid submission`;
    -   `evaluation failed`;
    -   `success`.
5.  Do not treat a missing branch as equivalent to successful
    collection.

### 4.2. Internal Generators Are Mixed with Participants

**Priority: Critical for leaderboard and curriculum integrity.**

`config/projects.json` includes an internal `lab` project that permits
generator modes such as `model`, `deterministic_mutation`, `search`, and
`reference`.

The evidence included the following internal generators: -
`ace-synthesizer`: 3 attempts, 3 accepted; - `lab-known-solution`: 4
attempts, 4 accepted; - `lab-proposer`: 17 attempts, 11 accepted.

In total, 18 of the 24 records were accepted.

By its nature, `lab-known-solution` is a control/reference generator,
not an independent competing architecture. However, `curriculum.py`
advances to subsequent levels after any accepted record, including
internal reference solutions. Internal records can also affect novelty
and aggregate statistics. For speed tasks, where structural uniqueness
may be part of the acceptance or novelty logic, this mixing can be
particularly consequential.

**Risks**

-   An internal baseline may improve the overall leaderboard.
-   A reference solution may unlock subsequent levels.
-   The novelty of external participants may be calculated in the
    context of internal generators.
-   Statistics for laboratory generators may be mistaken for results
    from a separate participant.

**Recommended actions**

Separate records into at least three classes:

1.  `PARTICIPANTS` --- systems being compared against one another.
2.  `RESEARCH_GENERATORS` --- proposers, mutation systems, search
    algorithms, and other hypothesis-generation tools.
3.  `CONTROL_GENERATORS` --- reference solutions, known solutions, and
    control baselines.

The status of ACE should also be explicitly defined: - an independent
participant; - a research generator; - or a component that assists
another participant.

Reference/baseline records should not automatically affect participant
rankings or curriculum progression. Each report should clearly state
which record classes are included in its metrics.

### 4.3. Branch Protection Is Disabled

**Priority: High.**

At the time of review: - `main`: `protected: false`; - `lab-ledger`:
`protected: false`; - `workflow-logs`: `protected: false`.

This is especially important for the evidence ledger. A hash chain helps
detect changes to records, but if an actor or faulty process can rewrite
the entire history and recalculate subsequent hashes, the chain alone
does not provide independent immutability.

**Recommended actions**

-   Enable rulesets or branch protection.
-   Prohibit force pushes and deletion of critical branches.
-   Restrict direct writes to `lab-ledger`.
-   Require workflow checks or review for changes.
-   Explicitly define which automation workflows are allowed to bypass
    protections.
-   Consider independent signed checkpoints or periodic external
    anchoring of the ledger's root hash.

A hash chain is a useful integrity mechanism, but it is not a substitute
for protecting repository history and maintaining independent
checkpoints.

### 4.4. Provenance SHA Validation Is Not Strict Enough

**Priority: High.**

`polygon/submission.py` checks whether `project_sha` looks like a
40-character hexadecimal SHA. That format check does not establish that
the commit: - exists; - belongs to the specified repository; - is
reachable from the declared branch; - corresponds to the source code
that was actually evaluated.

`polygon/ace_bridge.py` uses a `project_sha` consisting of 40 zeroes.
This is a placeholder, not a real commit identifier.

**Risk**

Evidence may refer to a fictitious or unverified source revision. This
weakens reproducibility and confidence in comparisons.

**Recommended actions**

For every submission, store and validate: - canonical repository; -
branch/ref; - commit SHA; - confirmation that the commit exists in that
repository; - relationship between the commit and the declared
branch/ref; - generator name and version; - candidate/source digest; -
task ID and task digest; - evaluator version; - environment/runtime
metadata; - validation result and evidence reference.

For the ACE bridge, pass the real `GITHUB_SHA` or the SHA of the
Cognitive/ACE source repository, depending on which code is considered
the source of the candidate. Do not use an all-zero SHA as provenance.

### 4.5. Manual Intake Does Not Preserve Source Code

**Priority: High.**

`lab-session.yml` runs `polygon.evaluate` with the
`--sources out/sources` argument.

However, `.github/workflows/lab-intake.yml` does not pass `--sources`.
`polygon.publish` saves source artifacts only when this argument is
provided.

**Consequence**

A solution accepted through manual intake may be added to the evidence
records without its source code being retained in the expected
`candidates/` directory. This weakens: - reproducibility; - subsequent
analysis; - the ability to use an accepted candidate as a parent or
source of inspiration; - investigation of discrepancies between the
submitted code and the published result.

**Recommended actions**

1.  Add `--sources` to the manual workflow.
2.  Add a test that verifies the source artifact exists after a
    successful publish.
3.  Link the source artifact to its evidence record through a digest.
4.  Verify that the saved source matches the code that was actually
    evaluated.

------------------------------------------------------------------------

## 5. Experimental Methodology and Metrics

### 5.1. `choice_gain` Is a Useful Signal, but Not Proof

**Priority: High for research validity.**

In `polygon/compare.py`, `choice_gain` compares weighted overall success
with the unweighted mean of task success rates.

This is not a full counterfactual model of uniform attempt allocation,
particularly when tasks differ in difficulty, cost, or variance.

**Recommendation**

For now, treat `choice_gain` as a descriptive metric, not as proof that
a task-selection strategy is superior.

For a stronger conclusion, run a controlled comparison of: - random task
selection; - utility-based selection; - information-gain selection; -
learned task selection.

Ensure that all strategies receive equal: - attempt budgets; - time and
compute limits; - sets of available tasks; - starting conditions; -
evaluation rules.

Report confidence intervals, variation across independent runs, and the
number of observations.

### 5.2. A Self-Model Brier Score Is Not the Same as Full Self-Understanding

The Brier score can measure forecast calibration, but it does not
capture the full ability of a system to understand its own capabilities
and limitations.

**Potential additions**

-   calibration across different task classes;
-   selective prediction and appropriate abstention;
-   uncertainty-awareness evaluation;
-   resource-usage prediction;
-   prediction of learning success;
-   detection of tasks outside known capabilities;
-   comparison of stated confidence with actual performance on unseen
    tasks.

It is important to distinguish: - calibration; - metacognitive
accuracy; - capability discovery; - resource prediction; -
task-selection quality.

### 5.3. Hidden Tests Are Not a Formal Proof

`solve_tasks.hidden_inputs` generates 42 inputs per run: 2 fixed inputs
and 40 random inputs.

This is more useful than checking a single example, but it does not
prove correctness across the entire input space.

**Recommended actions**

-   Add property-based tests.
-   Add metamorphic tests.
-   Use exhaustive testing for small finite input spaces.
-   Preserve random seeds and test input sets.
-   Distinguish `tested`, `statistically validated`, and
    `formally verified`.
-   Do not label a solution formally verified if it has only been
    checked against sampled inputs.

### 5.4. The Speed Benchmark Needs Stronger Statistical Treatment

The speed benchmark uses 9 measurement rounds, a target measurement
duration of approximately `TARGET_SECONDS=0.005`, and overhead
subtraction.

For very short tasks, interpreter, runner, and measurement overhead can
account for a substantial portion of the result.

**Recommended actions**

-   Adaptively increase the number of repetitions until the measurement
    interval is sufficiently long.
-   Run multiple independent benchmark sessions.
-   Store raw measurements, not only aggregate values.
-   Record CPU, Python version, OS, runner image, and environment
    parameters.
-   Report medians and dispersion/confidence intervals.
-   Distinguish statistically detectable improvements from practically
    meaningful ones.
-   Avoid ranking candidates based on tiny differences when measurement
    noise is comparable to the observed effect.

------------------------------------------------------------------------

## 6. Candidate Execution Security

`AGENTS.md` explicitly states that the current isolation mechanism is a
development boundary, not a hostile-code sandbox. This is an important
and appropriate warning.

`polygon/isolation.py` applies process, CPU, memory, time, and file
limits, uses a reduced environment, and creates a temporary working
directory. These are useful measures for reducing the risk of accidental
or limited malicious behavior.

However, they should not be interpreted as reliable isolation for
arbitrary untrusted code.

### If Submissions May Be Hostile

Consider: - containerization with separate namespaces; - network
isolation by default; - seccomp and system-call restrictions; - a
read-only filesystem, except for a dedicated temporary area; - a
separate unprivileged user; - restrictions on available devices and
mounts; - disposable runners or virtual machines; - gVisor or
Firecracker for a stronger isolation boundary; - complete environment
cleanup after every run.

### What Is Already Done Well

The workflows separate secrets and execution stages: - the Gemini secret
is used during the propose stage; - evaluation runs without secrets; -
publishing has write access but should not execute candidate code.

This is a sound separation of privileges. It should be preserved and
reinforced with tests and explicit permissions.

**Principle:** The publisher should publish evidence that has already
been produced; it should not execute untrusted code.

------------------------------------------------------------------------

## 7. CI, Code Quality, and Test Coverage

On the reviewed HEAD `409789d`, CI was successful. An older CI failure
on an earlier commit should not be treated as the current state if a
subsequent run on the current revision passes.

### 7.1. Ruff/Lint Coverage Gap

The root `pyproject.toml` excludes the following from Ruff: -
`cognitive`; - `scripts/health_check.py`; - `.github/scripts`.

The root workflow runs `ruff check .` and pytest, and cognitive has
separate tests. However, a separate Ruff lint step for `cognitive/` was
not run.

**Recommended actions**

-   Add a dedicated lint step for `cognitive/`.
-   Reassess whether `scripts/health_check.py` should be excluded.
-   Add tests for the root health check.
-   Include `.github/scripts` in quality checks if they contain
    executable logic.

### 7.2. Nested GitHub Workflows Under `cognitive/`

There are workflow files under `cognitive/.github/workflows`. GitHub
Actions does not execute workflow files located in a repository
subdirectory as ordinary root-level workflows.

With root workflows already present, this is not necessarily a
functional defect, but it can create the misleading impression that the
nested workflows are active.

**Recommended actions**

-   Remove them if they are obsolete.
-   Or move/archive them as historical examples.
-   Or explicitly document that they are inert/reference files.

### 7.3. Improve Integration Testing

In addition to unit tests, the project needs end-to-end tests for the
entire lifecycle:

`submission → validation → evaluation → evidence → ledger → comparison → report`.

Test these cases separately: - missing branch; - inaccessible
repository; - invalid schema; - nonexistent commit SHA; - duplicate
submission; - repeated publish run; - corrupted ledger; - missing source
artifact; - candidate exceeding resource limits; - workflow interruption
between evaluation and publication.

------------------------------------------------------------------------

## 8. Evidence Ledger and Reproducibility

The presence of `lab-ledger`, evidence records, and a hash chain is a
strong architectural feature.

However, a research platform must make it possible to independently
reproduce and verify its evidence.

### Recommendations

Each record should contain sufficient provenance: -
project/repository; - commit SHA and ref; - candidate digest; - task
digest; - evaluator version; - generator version; - runtime/container
image; - dependency versions; - random seed; - raw measurements; - final
metrics; - source and log references; - timestamp and workflow run
identifier.

The project should also document: - rules for republishing; - publish
idempotency; - conflict handling; - correction procedures for erroneous
records; - recovery after partial failures.

The hash chain should be complemented by branch protection and
independent checkpoints.

------------------------------------------------------------------------

## 9. GitHub Issues and Workflow State

At the time of the audit, issue #1 was open with a health alert. It
referred to an initial CI failure and an inability to read
`workflow-logs`.

However, by the time of review: - CI on the current HEAD was green; -
the `workflow-logs` branch existed.

The alert therefore appeared potentially stale. This does not
necessarily mean the issue is incorrect: it may document a historical
incident or a different aspect of log availability.

**Recommended actions**

-   Check whether the original problem still occurs.
-   Update the issue with the actual current status.
-   Close it if the acceptance criteria have been met.
-   Otherwise, clarify the remaining failure mode and add reproducible
    steps.

The latest Lab Session `49363523060` was `in_progress` and waiting for a
slot at the time of review. Therefore, the absence of a final
`REPORT.md` on the ledger branch should not, by itself, be treated as a
defect: the session may simply not have completed publication yet.

------------------------------------------------------------------------

## 10. Licensing

The repository's GitHub metadata showed `license=null` at the time of
review. An MIT LICENSE exists under `cognitive/`, but it applies to the
cognitive subtree and does not, by itself, establish a license for the
entire `Aether_Lab` repository.

**Recommended actions**

-   Determine the license for `polygon/` and the infrastructure.
-   Verify the origin and licensing of imported code.
-   Explicitly state whether a root-level license applies to every
    directory.
-   Preserve separate licenses and attribution notices for subtrees
    where required.
-   Add a root `LICENSE` and/or `NOTICE` after an appropriate legal
    review.

Do not automatically assume that the MIT license under `cognitive/`
applies to the entire repository.

------------------------------------------------------------------------

## 11. Documentation and Research Protocol

The documentation already includes README, AGENTS, PLAN, ARCHITECTURE,
CHANGELOG, and ACE documentation. This is a good foundation, but the
README does not fully explain the comparison protocol, participant
categories, trust boundaries, or methodological limitations.

### Recommended Document: `RESEARCH_PROTOCOL.md`

It should define:

1.  What qualifies as an experiment.
2.  What qualifies as a successful result.
3.  The distinction between a participant, generator, and baseline.
4.  How control groups are constructed.
5.  How leakage between training, holdout, and benchmark data is
    prevented.
6.  How equal compute budgets are enforced.
7.  How repeated attempts are handled.
8.  How novelty and curriculum progression are calculated.
9.  Which metrics are descriptive and which support a hypothesis.
10. How an experiment can be reproduced.
11. The limitations of the evaluator and sandbox.
12. How results are promoted into production.

The README should briefly explain these rules and link to the full
protocol.

------------------------------------------------------------------------

## 12. What the Project Already Does Well

An audit should not focus exclusively on problems. `Aether_Lab` already
has several strong architectural decisions:

-   Separation of the workflow into
    `PROPOSE → COLLECT → EVALUATE → PUBLISH → NEXT SESSION`.
-   Distinct stages for hypothesis generation, collection, evaluation,
    and publication.
-   Separation of secrets: evaluation runs without secrets, and
    publishing does not execute candidate code.
-   GitHub Actions pinned by SHA.
-   Evidence Ledger and hash chain.
-   Novelty recalculation during publication in `publish.py`.
-   Modular `polygon/` structure.
-   A separate `cognitive/` area for ACE, rather than merging cognition
    and evaluation into one monolith.
-   Bounded DSL in ACE.
-   Avoidance of `eval`/`exec` in the relevant logic.
-   CEGIS, holdout, and counterexample search.
-   Transactional memory ledger and verification of saved skills.
-   Watchdog, experiment budgets, and workflow-log archiving.
-   An explicit warning that the current isolation is not a full
    hostile-code sandbox.

These are good foundations. The next step is to make the guarantees and
limitations of these mechanisms testable and unambiguous.

------------------------------------------------------------------------

## 13. Prioritized Improvement Roadmap

### P0 --- Before Using the Lab for Real Participant Comparisons

1.  Create and verify `lab-submissions` intake for Reverse and Genesis.
2.  Add an end-to-end external-intake test.
3.  Separate participants, research generators, and control generators.
4.  Exclude reference solutions from participant leaderboards and
    curriculum progression.
5.  Remove the placeholder SHA from the ACE bridge.
6.  Validate that each commit belongs to the specified repository/ref.
7.  Enable branch protection for `main` and `lab-ledger`.
8.  Fix manual intake so that source artifacts are preserved.

### P1 --- Before Drawing Serious Research Conclusions

9.  Clarify the methodology behind `choice_gain`.
10. Introduce controlled comparisons of task-selection strategies with
    equal budgets.
11. Improve self-model evaluation.
12. Add property-based and metamorphic tests.
13. Improve speed benchmark statistics and preserve raw measurements.
14. Add complete provenance and environment metadata.
15. Add integration tests for the entire evaluation/publication
    pipeline.

### P2 --- Quality, Security, and Maintainability

16. Add cognitive linting to CI.
17. Test the root health check and `.github/scripts`.
18. Resolve the status of nested cognitive workflows.
19. Define a root-level license.
20. Write `RESEARCH_PROTOCOL.md`.
21. Improve the README to explain roles, trust boundaries, evidence, and
    limitations.
22. Harden the sandbox if the platform accepts untrusted external code.
23. Add independent signed ledger checkpoints.
24. Verify the complete migration of required components from
    `Evolution_Lab` and `Cognitive_Lab`.

------------------------------------------------------------------------

## 14. Proposed Target Structure for Research Areas

It makes sense to keep four research areas within `Aether_Lab`.

### 14.1. Evaluation Research

`polygon/` --- neutral protocol, evaluator, evidence, benchmarks, and
comparison. It should not be optimized to favor any one architecture.

### 14.2. Cognitive Research

`cognitive/` --- ACE, memory, reasoning, self-modeling, verification,
and cognitive capabilities.

### 14.3. Evolution Research

Research into mutation, search, curriculum, selection, and evolution
strategies. It is preferable to develop these as research mechanisms and
adapters rather than duplicating production code in the lab without a
clear need.

### 14.4. Integration Research

Experiments involving interactions between cognition and evolution.
Integration should follow once the individual components have clear
metrics and reproducible results.

------------------------------------------------------------------------

## 15. The Boundary Between the Lab and Production

A strict boundary should be preserved:

-   `Aether_Lab` may generate candidates;
-   evaluate candidates;
-   collect evidence;
-   compare results;
-   prepare pull requests or promotion proposals.

However, `Aether_Lab` should not automatically modify production
`Aether_Reverse` merely because a candidate achieved a high score.

Promotion should require: - reproducible evidence; - passing
production-specific tests; - security and compatibility review; -
explicit human approval or a separate production gate; - a rollback
option.

A laboratory benchmark result and production readiness are two different
criteria.

------------------------------------------------------------------------

## 16. Final Assessment

`Aether_Lab` is a strong starting point for a research platform, but it
is too early to treat it as a fully reliable arbiter for comparisons
between external architectures.

The most important issues are not a lack of new algorithms, but the
reliability of the experimental pipeline:

-   external intake;
-   classification of participants and baselines;
-   evidence integrity and provenance;
-   source-code preservation;
-   metric methodology;
-   execution security;
-   reproducibility.

### Main Conclusion

**Do not rush to make Aether_Lab smarter. First make sure it can
reliably determine whether Aether has become smarter as a result of a
specific experiment.**

If the lab cannot reliably establish who participated, which code was
evaluated, under what conditions it ran, and how statistically
convincing the result is, adding more research mechanisms will increase
the volume of data---but not necessarily the quality of knowledge.

------------------------------------------------------------------------

## Appendix A. Key Files and Areas to Revisit

-   `config/projects.json` --- project list, branches, and permitted
    generators.
-   `polygon/collect.py` --- collection of external submissions.
-   `polygon/submission.py` --- submission and provenance validation.
-   `polygon/ace_bridge.py` --- ACE integration with the evaluator and
    source of the project SHA.
-   `polygon/publish.py` --- evidence publication and source
    preservation.
-   `polygon/curriculum.py` --- rules for unlocking subsequent levels.
-   `polygon/compare.py` --- comparative metric calculations.
-   `polygon/isolation.py` --- candidate execution limits.
-   `solve_tasks.hidden_inputs` --- generation of hidden test inputs.
-   `pyproject.toml` --- Ruff and test configuration.
-   `.github/workflows/` --- CI and laboratory pipeline.
-   `.github/workflows/lab-intake.yml` --- manual intake.
-   `lab-session.yml` --- session launch and evaluation arguments.
-   `AGENTS.md` --- isolation boundaries and working rules.
-   `README.md`, `ARCHITECTURE.md`, `PLAN.md`, `CHANGELOG.md` ---
    documentation.
-   `lab-ledger` --- evidence records, intake, and comparison artifacts.

## Appendix B. Change Status

During this audit: - no files were edited; - no commits were created; -
no branches were created or deleted; - no workflows were manually
triggered; - no issues were created, edited, or closed; - no branch
protection or repository settings were changed.

The audit was conducted in read-only mode.
