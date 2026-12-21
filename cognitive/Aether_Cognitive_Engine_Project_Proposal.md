# Aether Cognitive Engine (ACE)

## Project Proposal and Technical Architecture

**Status:** Research and architecture proposal\
**Proposed repository:** `ecooorg/Aether_Cognitive_Lab`\
**Relationship to existing projects:** Independent research project; no
changes to `Aether_Reverse` or `Evolution_Lab` are required\
**Initial operating model:** CPU-only, GitHub-native, no mandatory
external LLM API\
**Primary objective:** Develop a compact, continuously learnable
cognitive system that can acquire, verify, retain, and reuse skills
through experience.

------------------------------------------------------------------------

## 1. Executive Summary

Aether Cognitive Engine (ACE) is proposed as an independent research
system for developing Aether's own learning and problem-solving
capabilities without making a large language model or a third-party
inference API its cognitive foundation.

ACE is not intended to be another chatbot, a conventional code-evolution
pipeline, or a collection of unrelated AI modules. It is a unified
cognitive architecture built around three mutually reinforcing
capabilities:

1.  **Symbolic World Model** --- maintains an explicit model of task
    states, actions, constraints, transitions, and observed
    consequences.
2.  **Program Learning Engine** --- turns successful experience into
    reusable, executable skills by synthesizing small programs in a
    constrained domain-specific language (DSL).
3.  **Predictive Planner** --- chooses experiments and actions by
    estimating expected progress, information gain, cost, uncertainty,
    and risk.

The central learning mechanism is not merely storing successful answers.
ACE should infer the general procedure that made an outcome successful,
test that procedure against known examples and counterexamples, and
retain it as a verified skill only when it passes defined checks.

The recommended foundation is **counterexample-guided inductive
synthesis (CEGIS)**, combined with explicit state representations,
probabilistic outcome estimates, bounded planning, and a persistent
evidence ledger. The initial implementation should avoid unrestricted
self-generated Python execution. Candidate skills should use a small DSL
with a limited set of operations and a deterministic interpreter.

ACE should begin as a separate GitHub repository, using GitHub Actions
for short, reproducible, CPU-only experiments. Each run should load
prior state, perform a bounded experiment, record evidence and updated
state, and terminate. It should not keep a runner occupied while waiting
between experiments.

The first milestone is not general intelligence. It is a demonstrable,
measurable capacity to discover reusable procedures in well-defined task
families, improve through accumulated experience, and operate without
Gemini or another external LLM during the learning and evaluation loop.

------------------------------------------------------------------------

## 2. Why a Separate Project

The existing Aether ecosystem already contains important foundations,
including knowledge-graph structures, motivation signals, prediction,
planning, memory, and controlled evolution mechanisms. Reimplementing
these components inside ACE would create duplication and make later
integration harder.

At the same time, ACE has a different research objective from the
existing production-oriented system and from the code-evolution
experiments.

### 2.1 Relationship to Aether_Reverse

`Aether_Reverse` should remain the main Aether application and its
existing operating policies should remain authoritative. ACE should
initially be developed independently and should not modify production
behavior, production source code, or the existing autonomous-evolution
controls.

Where practical, ACE should define clean interfaces that could later
consume or export structured knowledge, predictions, verified skills, or
evaluation results. Integration should happen only after ACE
demonstrates repeatable value.

Relevant existing concepts to reuse or align with include:

-   Hypergraph-based knowledge representation.
-   Prediction and prediction-error signals.
-   Motivation and information-gain estimates.
-   Planning and outcome prediction.
-   SQLite-based archival memory.
-   Existing critic, evaluation, and safety-gate concepts.

The precise reuse boundary should be established by inspecting the
current interfaces before implementation. ACE should not assume that a
component is production-ready merely because a module or design document
exists.

### 2.2 Relationship to Evolution_Lab

`Evolution_Lab` explores controlled evolution of code. ACE has a broader
and distinct purpose: learning reusable cognitive procedures and
improving task-solving performance through experience.

Evolution_Lab may provide useful engineering patterns for candidate
evaluation, experiment records, and validation. Its current narrow
code-evolution task and its dependence on Gemini for proposal generation
should not define ACE's core learning loop.

ACE must be able to generate, test, and improve candidate skills without
requiring Gemini.

### 2.3 Repository boundary

Create a new repository:

`ecooorg/Aether_Cognitive_Lab`

Keep the initial project independent:

-   No changes to `Aether_Reverse`.
-   No changes to `Evolution_Lab`.
-   No production credentials or secrets.
-   No automatic deployment into production.
-   No permission to mutate external repositories.
-   No unrestricted execution of candidate-generated code.

This separation makes experiments reversible, results auditable, and
failures inexpensive.

------------------------------------------------------------------------

## 3. Research Objective and Success Criteria

### 3.1 Primary research question

Can a compact, CPU-oriented cognitive system learn reusable procedures
from task experience, improve its own performance over time, and select
informative experiments without relying on a large language model?

### 3.2 Operational objectives

ACE should demonstrate that it can:

1.  Represent a task as structured states, actions, observations, and
    constraints.
2.  Predict likely outcomes of candidate actions.
3.  identify uncertainty or missing knowledge that blocks progress.
4.  Propose bounded experiments that reduce uncertainty or improve
    performance.
5.  Infer reusable procedures from successful examples.
6.  Test candidate procedures against positive examples, negative
    examples, and generated counterexamples.
7.  Retain only verified skills, together with their evidence and
    limitations.
8.  Reuse previously learned skills on new but related tasks.
9.  Detect when a learned skill does not generalize and avoid applying
    it blindly.
10. Measure whether learning actually improves performance relative to
    fixed baselines.

### 3.3 What success does not mean

The project should not claim consciousness, subjective experience,
human-like desires, or general intelligence merely because it contains
motivation signals, memory, planning, or self-modification mechanisms.

The initial target is **verifiable autonomous skill acquisition** in
bounded domains. Broader reasoning and open-ended autonomy are later
research questions, not assumptions.

------------------------------------------------------------------------

## 4. Core Architecture

ACE should be one integrated cognitive cycle, not three independent
products.

### 4.1 Symbolic World Model

The World Model maintains an explicit representation of the environment
or problem domain.

A minimal model should represent:

-   **State:** the relevant facts at a given point.
-   **Action:** an operation that may change the state.
-   **Transition:** the observed or predicted change caused by an
    action.
-   **Constraint:** a condition that must remain true or must be
    satisfied.
-   **Observation:** evidence received from an experiment or task.
-   **Uncertainty:** confidence or probability associated with a state,
    transition, or prediction.
-   **Goal condition:** a testable description of a desired state.

A transition can be represented conceptually as:

`P(s_next | s_current, action, context)`

The first implementation does not need a large learned dynamics model.
It can begin with explicit transition rules and empirical outcome
statistics, then introduce probabilistic estimates where the evidence
supports them.

The World Model should distinguish carefully between:

-   A fact directly observed.
-   A rule inferred from observations.
-   A hypothesis not yet tested.
-   A prediction.
-   A known counterexample.

This distinction is essential for preventing uncertain assumptions from
silently becoming trusted knowledge.

### 4.2 Program Learning Engine

The Program Learning Engine converts examples and experience into
reusable procedures.

Instead of generating arbitrary source code, ACE should initially
synthesize programs in a small, typed DSL. The DSL is both the language
of candidate skills and a safety boundary.

Potential initial operations include:

-   Read structured input.
-   Select or filter records.
-   Map a permitted transformation.
-   Sort and group values.
-   Compare values or structures.
-   Apply bounded arithmetic.
-   Traverse a permitted graph representation.
-   Compute simple metrics.
-   Check predicates and invariants.
-   Compose previously verified skills.

The initial DSL should be deliberately small. New operations should be
added only when a benchmark demonstrates that they are needed and their
semantics can be tested.

A skill should include more than its program body. Its record should
also contain:

-   Skill identifier and version.
-   Input and output types.
-   Preconditions.
-   Postconditions.
-   Applicable task family.
-   Known limitations.
-   Training examples.
-   Holdout examples.
-   Counterexamples encountered.
-   Verification status.
-   Evidence and provenance.
-   Estimated cost and execution bounds.

### 4.3 Predictive Planner

The planner selects the next action or experiment.

It should consider:

-   Expected progress toward the active goal.
-   Expected information gain.
-   Reduction in uncertainty.
-   Potential to acquire a reusable capability.
-   Execution cost.
-   Time and resource limits.
-   Failure probability.
-   Safety and policy constraints.

A conceptual utility function is:

`U(a) = ExpectedProgress + InformationGain + GrowthPotential - Cost - Risk`

This is a design expression, not a claim that all terms are already
measurable or should receive arbitrary fixed weights. Each term must be
operationally defined for the relevant benchmark. Weights should be
calibrated from evidence and evaluated against simple baselines.

Hard constraints must be checked before utility ranking. An action that
violates a safety rule, resource limit, or execution policy must be
rejected regardless of its estimated utility.

The initial planner should use bounded search, such as breadth-limited
search or beam search, over a small candidate action space. It should
not attempt unrestricted long-horizon planning.

------------------------------------------------------------------------

## 5. The Core Learning Method: CEGIS

The recommended learning foundation is **Counterexample-Guided Inductive
Synthesis (CEGIS)**.

CEGIS provides a disciplined loop for proposing a candidate program,
checking it, and refining it when a counterexample demonstrates a
failure.

### 5.1 Learning cycle

1.  **Collect examples:** gather structured input-output examples from
    tasks or experiments.
2.  **Form a specification:** express the desired behavior as testable
    constraints and examples.
3.  **Generate a candidate:** synthesize a DSL program that appears to
    satisfy the specification.
4.  **Run verification:** test types, preconditions, postconditions,
    invariants, resource bounds, and known examples.
5.  **Search for counterexamples:** use generated cases, adversarial
    cases, and held-out data to find failures.
6.  **Refine the candidate:** use counterexamples to constrain the next
    synthesis attempt.
7.  **Evaluate generalization:** test on a holdout set not used during
    candidate construction.
8.  **Register the skill:** retain the candidate only if it meets the
    acceptance policy.
9.  **Record evidence:** preserve the specification, test cases,
    counterexamples, metrics, and version history.

### 5.2 Why this approach

A candidate that passes only its training examples may simply memorize
them. Counterexample-guided refinement and holdout evaluation provide
stronger evidence that it has learned a reusable rule.

CEGIS also fits the initial resource constraints: the system can work
with compact symbolic representations and bounded search rather than
requiring a large neural model or GPU.

### 5.3 Limits

CEGIS is not a universal solution to arbitrary reasoning. Its
effectiveness depends on the DSL, the quality of the specification, the
candidate search strategy, and the availability of meaningful tests or
verifiers.

The project must report these limits and avoid presenting success on
narrow synthetic tasks as evidence of general intelligence.

------------------------------------------------------------------------

## 6. End-to-End Cognitive Cycle

The integrated ACE cycle should be:

1.  **Observe** --- receive a task, state, or new result.
2.  **Represent** --- update the structured World Model.
3.  **Assess** --- identify goal gaps, uncertainty, prediction errors,
    and violated expectations.
4.  **Generate goals** --- propose bounded learning or task goals
    derived from measurable gaps.
5.  **Prioritize** --- reject prohibited actions and rank permitted
    candidates.
6.  **Predict** --- estimate outcomes, costs, uncertainty, and possible
    information gain.
7.  **Experiment** --- execute one bounded, permitted action.
8.  **Compare** --- evaluate the actual result against the prediction.
9.  **Learn** --- update transition statistics and synthesize candidate
    procedures.
10. **Verify** --- test candidate skills and search for counterexamples.
11. **Consolidate** --- register verified skills and update the evidence
    ledger.
12. **Reflect** --- update confidence, known limitations, and future
    experiment priorities.

A run should have explicit limits on actions, wall-clock time, memory,
candidate count, and execution cost. When a limit is reached, ACE should
save its state and stop cleanly.

------------------------------------------------------------------------

## 7. Memory and Persistent Learning

ACE needs durable learning state. GitHub Actions artifacts alone are not
an adequate long-term memory system because artifacts are intended for
run outputs and have retention limits.

### 7.1 Memory layers

**A. Verified Skill Library**

Stores accepted DSL programs, their interfaces, preconditions,
postconditions, versions, and evidence.

**B. Experience Ledger**

Append-only records of experiments, observations, predictions, outcomes,
failures, counterexamples, and evaluation metrics.

**C. World Model Store**

Stores structured domain facts, transition estimates, constraints,
hypotheses, and confidence values.

**D. Model and Benchmark Snapshots**

Stores versioned state snapshots that make experiments reproducible and
permit comparisons across revisions.

### 7.2 Evidence-first memory

Every learned item should preserve its provenance. ACE should be able to
answer:

-   What evidence supports this rule?
-   Which examples were used to infer it?
-   Which tests were held out?
-   Which counterexamples were found?
-   Under what conditions is the skill valid?
-   Which version of the learner created it?
-   Has the skill been reevaluated after relevant changes?

A memory entry without evidence should be marked as a hypothesis or
unverified observation, not as a verified skill.

### 7.3 Storage strategy

For the initial GitHub-native implementation:

-   Keep source code, schemas, benchmark definitions, and documentation
    in the main branch.
-   Use a dedicated branch such as `ace-ledger` for compact, versioned
    learning state.
-   Use GitHub Actions artifacts for temporary logs, reports, and
    diagnostic bundles.
-   Periodically compact append-only records into versioned snapshots.
-   Avoid committing large generated datasets or unbounded logs.
-   Define deterministic serialization and schema migrations from the
    beginning.

The ledger branch should be updated only by a narrowly scoped trusted
workflow after validation. Candidate programs must never receive write
credentials.

------------------------------------------------------------------------

## 8. Safety, Verification, and Trust Boundaries

ACE should be designed so that learning and execution are separated by
explicit verification gates.

### 8.1 Candidate execution

-   Candidate skills use the constrained DSL interpreter.
-   No unrestricted `eval`, shell execution, or arbitrary Python
    execution.
-   No network access from candidate execution.
-   Strict limits on input size, recursion or iteration, memory, and
    runtime.
-   Deterministic behavior wherever practical.
-   Explicit type checking and validation of inputs and outputs.

If later research requires native code execution, it must be introduced
as a separate, isolated capability with its own threat model and
approval gate.

### 8.2 Permission separation

Use distinct workflow roles:

**Experiment workflow** - Reads source and approved state. - Runs
bounded experiments. - Produces candidate results and reports. - Has no
permission to change production repositories or secrets.

**Verification workflow** - Re-runs required tests and independent
checks. - Validates the candidate's evidence and resource bounds. - Does
not trust claims made by the experiment process.

**Trusted finalization workflow** - Accepts only validated,
schema-compliant outputs. - Has the minimum permissions needed to update
the learning ledger. - Never executes candidate code with write
credentials.

### 8.3 GitHub Actions security

-   Use least-privilege `GITHUB_TOKEN` permissions.
-   Pin third-party Actions to full commit SHAs.
-   Do not expose secrets to untrusted pull-request code or candidate
    execution.
-   Treat artifacts and generated files as untrusted until validated.
-   Keep production credentials out of the ACE repository.
-   Require review before changing workflow permissions or trusted
    finalization logic.
-   Keep an auditable record of every accepted learning-state update.

### 8.4 Failure behavior

If verification fails, a run times out, or state cannot be validated:

-   Do not register the candidate skill.
-   Preserve diagnostic evidence where safe.
-   Keep the last known-good state intact.
-   Mark the run as failed or inconclusive.
-   Do not silently relax acceptance criteria.

------------------------------------------------------------------------

## 9. GitHub-Native Infrastructure

The first implementation should require no local development machine for
routine experiments. Source changes, reviews, manual runs, and result
inspection can be performed through GitHub's web interface.

### 9.1 Execution model

Use short, stateless GitHub Actions jobs:

1.  Start a run manually or through an approved trigger.
2.  Check out the repository and load the latest validated ledger state.
3.  Run a bounded experiment.
4.  Validate outputs and state changes.
5.  Save reports and temporary diagnostics as artifacts.
6.  Update the ledger only through the trusted finalization path.
7.  Terminate the runner.

Do not use a long-running loop that sleeps while occupying a runner.
Between experiments, persist state and release the runner.

### 9.2 Initial resource assumptions

Design for ordinary GitHub-hosted CPU runners. The initial system should
not require a GPU, a persistent server, or a continuously running
process.

Exact runner capacity, quotas, concurrency, artifact retention, and
billing terms can change and must be checked against current GitHub
documentation before implementation. The architecture should remain
viable under conservative CPU, memory, storage, and job-duration limits.

### 9.3 Suggested workflows

-   `ace_ci.yml` --- linting, type checks, unit tests, schema
    validation.
-   `ace_experiment.yml` --- one bounded experiment, manually triggered
    initially.
-   `ace_evaluation.yml` --- benchmark suite and baseline comparison.
-   `ace_finalize_ledger.yml` --- validate and persist approved
    learning-state updates.
-   `ace_compact_ledger.yml` --- compact old records into snapshots.
-   `ace_reproducibility.yml` --- rerun a recorded experiment from its
    inputs and version metadata.

Initially, manual execution is preferable to frequent scheduling.
Scheduled runs can be added after state integrity and reproducibility
are established.

------------------------------------------------------------------------

## 10. Proposed Repository Structure

``` text
Aether_Cognitive_Lab/
├── README.md
├── pyproject.toml
├── LICENSE
├── CONTRIBUTING.md
├── SECURITY.md
├── ace/
│   ├── core/
│   │   ├── cycle.py
│   │   ├── goals.py
│   │   ├── limits.py
│   │   └── interfaces.py
│   ├── world_model/
│   │   ├── state.py
│   │   ├── transitions.py
│   │   ├── constraints.py
│   │   └── uncertainty.py
│   ├── program_learning/
│   │   ├── dsl/
│   │   ├── synthesizer.py
│   │   ├── cegis.py
│   │   └── refinement.py
│   ├── planner/
│   │   ├── candidates.py
│   │   ├── utility.py
│   │   └── bounded_search.py
│   ├── skill_library/
│   │   ├── registry.py
│   │   ├── schema.py
│   │   └── validation.py
│   ├── verification/
│   │   ├── types.py
│   │   ├── invariants.py
│   │   ├── counterexamples.py
│   │   └── acceptance.py
│   └── memory/
│       ├── ledger.py
│       ├── snapshots.py
│       └── serialization.py
├── benchmarks/
│   ├── task_families/
│   ├── datasets/
│   ├── baselines/
│   └── scoring/
├── experiments/
│   ├── configs/
│   └── reports/
├── state/
│   ├── schemas/
│   └── examples/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── regression/
├── docs/
│   ├── ACE_ARCHITECTURE.md
│   ├── ACE_LEARNING_PROTOCOL.md
│   ├── ACE_WORLD_MODEL.md
│   ├── ACE_BENCHMARKS.md
│   ├── ACE_GITHUB_INFRASTRUCTURE.md
│   └── ACE_ROADMAP.md
└── .github/
    └── workflows/
        ├── ace_ci.yml
        ├── ace_experiment.yml
        ├── ace_evaluation.yml
        ├── ace_finalize_ledger.yml
        ├── ace_compact_ledger.yml
        └── ace_reproducibility.yml
```

The structure is a target layout, not a requirement to create every file
in the first commit. Begin with the smallest vertical slice that can run
an experiment end to end.

------------------------------------------------------------------------

## 11. Benchmark and Evaluation Strategy

ACE must be evaluated on whether it learns and generalizes, not on how
many modules it contains or how sophisticated its architecture appears.

### 11.1 Benchmark families

Start with small, deterministic task families that can be represented in
the DSL.

Examples:

-   Sorting, filtering, grouping, and transformation tasks.
-   Rule induction from structured examples.
-   Graph traversal and graph transformation.
-   Constraint satisfaction in bounded domains.
-   Sequence and state-transition prediction.
-   Composing previously learned skills into a new procedure.
-   Detecting when a known skill's preconditions do not hold.

Task families should increase in difficulty gradually. Each family
should have a clearly specified input format, expected output, scoring
rule, and test split.

### 11.2 Required baselines

Compare ACE against at least:

1.  A fixed hand-written baseline.
2.  A simple heuristic or search baseline.
3.  A memorization baseline where relevant.
4.  ACE with learning disabled.
5.  ACE with the relevant learning component disabled, to measure its
    contribution.

Where appropriate, compare against an external LLM only as an optional
reference, not as a dependency of the ACE system.

### 11.3 Metrics

Measure:

-   Task success rate.
-   Generalization to unseen examples.
-   Number of examples required to learn a skill.
-   Skill reuse rate.
-   Improvement across repeated experience.
-   Counterexample discovery rate.
-   False acceptance rate for candidate skills.
-   Prediction calibration and error.
-   Experiment cost, runtime, and memory.
-   Regression rate on previously solved tasks.
-   Reproducibility across seeds and runs.
-   Performance with external LLM access disabled.

A key metric is **learning progress**: whether performance improves as
ACE accumulates experience, compared with a non-learning baseline under
the same task budget.

### 11.4 Experimental discipline

-   Separate training, validation, and holdout data.
-   Avoid tuning acceptance thresholds on the final test set.
-   Record random seeds and exact code/configuration versions.
-   Repeat experiments across multiple seeds where meaningful.
-   Report failures and inconclusive outcomes.
-   Keep benchmark definitions stable across comparisons.
-   Publish raw metrics alongside aggregate scores.

Do not choose arbitrary headline thresholds before obtaining a baseline.
First establish a reproducible baseline, then define acceptance criteria
that are demanding but justified by observed variance and task
difficulty.

### 11.5 Independence test

A dedicated test must verify that the learning and evaluation loop runs
with all external LLM credentials absent.

The test should confirm that ACE can:

-   Load its own state.
-   Select a task or experiment from the approved task space.
-   Generate candidate DSL skills.
-   Verify and refine candidates.
-   Update its learning ledger through the trusted workflow.
-   Reuse verified skills.
-   Produce a reproducible report.

This does not prove that ACE can replace an LLM for unrestricted
language understanding. It demonstrates independence within the
supported task domain.

------------------------------------------------------------------------

## 12. Development Roadmap

The roadmap is staged so that each phase produces a testable artifact
and a clear go/no-go decision.

### ACE-0 --- Foundation

**Goal:** Establish the repository, schemas, deterministic execution,
and CI.

Deliverables: - Repository skeleton and technical documentation. - Typed
data models for tasks, states, actions, skills, and evidence. - Minimal
DSL parser and interpreter. - Resource limits and deterministic test
harness. - CI workflow. - Versioned experiment record format.

Exit criteria: - A small example task can run end to end. - Outputs are
deterministic where expected. - Invalid DSL programs are rejected. - CI
passes without external API credentials.

### ACE-1 --- Symbolic World Model

**Goal:** Represent and update explicit task states and transitions.

Deliverables: - State and transition schemas. - Constraint
representation. - Observation and prediction records. - Basic transition
statistics. - Tests for state updates and consistency.

Exit criteria: - ACE can predict simple state transitions. - It
distinguishes observations from hypotheses and predictions. - Prediction
errors are recorded and measurable.

### ACE-2 --- Program Learning

**Goal:** Learn reusable procedures from examples.

Deliverables: - Initial DSL operation set. - Candidate synthesis
strategy. - CEGIS loop. - Counterexample generation and refinement. -
Skill registry and evidence records.

Exit criteria: - ACE learns at least one reusable procedure in more than
one task instance. - Candidate skills are tested on holdout cases. -
Failed candidates are rejected and their counterexamples retained.

### ACE-3 --- Predictive Planning

**Goal:** Select useful experiments under explicit limits.

Deliverables: - Candidate action generator. - Cost and risk estimates. -
Information-gain estimate. - Bounded search planner. - Comparison with
heuristic baselines.

Exit criteria: - Planner decisions are explainable from recorded
signals. - Hard constraints are enforced before ranking. - Planning
improves a defined metric over a simple baseline on selected tasks.

### ACE-4 --- Autonomous Learning Loop

**Goal:** Connect observation, goal selection, experimentation,
synthesis, verification, and memory.

Deliverables: - End-to-end bounded learning cycle. - Persistent
experience ledger. - Skill reuse and composition. - Failure recovery and
state validation. - Reproducible multi-run experiments.

Exit criteria: - ACE improves on a defined task family through
accumulated experience. - Improvements are reproducible and not
explained by data leakage. - Invalid or unverified skills do not enter
the trusted library.

### ACE-5 --- Shadow Integration

**Goal:** Test interoperability with the existing Aether ecosystem
without changing production behavior.

Deliverables: - Read-only adapters or export formats. - Mapping between
ACE skills/evidence and compatible Aether representations. - Shadow-mode
evaluation report. - Explicit integration proposal and risk assessment.

Exit criteria: - Integration demonstrates measurable value. - No
production mutation is required. - The owner explicitly approves any
subsequent integration work.

------------------------------------------------------------------------

## 13. Key Design Decisions

The following decisions are recommended for the initial project:

  -----------------------------------------------------------------------
  Area                    Initial decision        Reason
  ----------------------- ----------------------- -----------------------
  Core approach           Neuro-symbolic,         Auditable, compact,
                          symbolic-first          CPU-friendly

  Learning method         CEGIS and skill         Produces testable
                          synthesis               reusable procedures

  Candidate language      Restricted typed DSL    Safer than arbitrary
                                                  generated code

  World model             Explicit states and     Interpretable and
                          empirical transitions   incrementally
                                                  extensible

  Planning                Bounded search          Predictable resource
                                                  use

  Neural networks         Not required initially  Avoid premature compute
                                                  and training complexity

  External LLM            Not required in core    Demonstrates genuine
                          loop                    operational
                                                  independence

  Runtime                 Python, CPU-only        Accessible on standard
                          initially               GitHub runners

  Persistence             Versioned ledger plus   Auditable long-term
                          snapshots               learning

  Experiments             Short GitHub Actions    Avoid persistent runner
                          jobs                    consumption

  Production integration  Shadow-only, later      Protect existing Aether
                                                  behavior
  -----------------------------------------------------------------------

These are initial engineering choices, not permanent restrictions. Any
change should be justified by benchmark evidence and documented
trade-offs.

------------------------------------------------------------------------

## 14. Main Risks and Mitigations

### 14.1 Narrow task capability

**Risk:** ACE may perform well only on a small set of synthetic tasks.

**Mitigation:** Use multiple task families, holdout evaluation, transfer
tests, and explicit reporting of the supported domain.

### 14.2 Overfitting and memorization

**Risk:** A candidate may pass familiar examples without learning the
underlying procedure.

**Mitigation:** Counterexamples, holdout sets, compositional tests, and
skill reuse on new instances.

### 14.3 Incorrect world-model assumptions

**Risk:** Inferred rules may be stored as facts and lead to cascading
errors.

**Mitigation:** Track evidence provenance and confidence; distinguish
observation, hypothesis, and verified rule.

### 14.4 Search explosion

**Risk:** Program synthesis and planning may become computationally
expensive.

**Mitigation:** Small DSL, bounded candidate generation, search budgets,
caching, incremental refinement, and early termination.

### 14.5 Unsafe candidate execution

**Risk:** Generated programs may perform unintended operations.

**Mitigation:** DSL interpreter, no network, no arbitrary shell or
Python execution, strict resource bounds, and isolated verification.

### 14.6 Corrupted or poisoned learning state

**Risk:** Invalid experiment output may contaminate persistent memory.

**Mitigation:** Append-only evidence, schema validation, independent
verification, trusted finalization, and last-known-good snapshots.

### 14.7 Misleading claims of autonomy

**Risk:** A narrow benchmark result may be presented as broad
intelligence or independence.

**Mitigation:** Define the supported domain, publish baselines and
limitations, and separate measured capability from speculation.

### 14.8 GitHub platform constraints

**Risk:** Runner limits, quotas, artifact retention, or scheduling
behavior may constrain experiments.

**Mitigation:** Keep jobs short, state external to runners, minimize
artifacts, and verify current GitHub limits before deployment.

------------------------------------------------------------------------

## 15. Implementation Principles

1.  **Evidence before complexity.** Add architectural complexity only
    when experiments show it is needed.
2.  **One integrated loop.** World modeling, learning, planning, and
    memory must exchange explicit data through stable interfaces.
3.  **Verified skills over raw output.** The product of learning is a
    tested procedure with known scope, not merely a generated answer.
4.  **No hidden state.** Predictions, assumptions, confidence, and
    decisions must be inspectable.
5.  **Bounded autonomy.** Every experiment has explicit action, time,
    memory, and cost limits.
6.  **Separation of powers.** Candidate generation, verification, and
    persistent-state finalization must not share unrestricted authority.
7.  **Reproducibility.** Every result must identify its code version,
    configuration, seed, inputs, and evaluation procedure.
8.  **No production mutation by default.** ACE remains an independent
    research environment until explicitly approved.
9.  **LLM independence as a measurable property.** The core benchmark
    loop must run with external LLM credentials absent.
10. **Incremental proof.** Each roadmap phase must demonstrate a working
    capability before the next phase begins.

------------------------------------------------------------------------

## 16. Initial Minimal Demonstrator

The first demonstrator should be deliberately small.

Suggested task: infer a reusable transformation rule from a set of
structured input-output examples, express it in the DSL, and apply it to
unseen examples.

The demonstrator should:

1.  Load a task specification and example set.
2.  Build a minimal state representation.
3.  Generate candidate DSL programs.
4.  Run candidates against the training examples.
5.  Use a counterexample or failing test to refine candidates.
6.  Evaluate the final candidate on a holdout set.
7.  Register the skill only if the acceptance policy passes.
8.  Store the complete evidence record.
9.  Load the skill in a later run and reuse it on a new instance.
10. Produce a report comparing learned performance with a fixed
    baseline.

This vertical slice will test the essential architecture before the
project invests in broad task coverage or more sophisticated planning.

------------------------------------------------------------------------

## 17. Decisions Required Before Implementation

The proposal recommends proceeding with ACE as a separate research
repository. Before implementation, the project owner should approve the
following:

1.  **Repository creation:** create `ecooorg/Aether_Cognitive_Lab` as a
    separate repository.
2.  **Initial scope:** begin with ACE-0 and the minimal demonstrator,
    not the entire roadmap at once.
3.  **Execution model:** use GitHub Actions and standard CPU runners
    initially.
4.  **Learning boundary:** use a restricted DSL and CEGIS; do not
    execute arbitrary candidate-generated code.
5.  **Independence requirement:** no external LLM API is required by the
    core learning/evaluation loop.
6.  **Persistence:** use a dedicated learning-ledger branch with a
    trusted finalization workflow.
7.  **Production boundary:** do not modify `Aether_Reverse` or
    `Evolution_Lab`; consider only shadow integration after evidence of
    value.
8.  **Evaluation policy:** establish baselines before setting final
    numerical acceptance thresholds.

No repository, branch, workflow, or source file is created or modified
by this proposal itself.

------------------------------------------------------------------------

## 18. Final Recommendation

Proceed with **Aether Cognitive Engine (ACE)** as a separate, CPU-first,
GitHub-native research project.

The strongest initial direction is a symbolic-first cognitive system
that learns verified programs through counterexample-guided synthesis,
uses an explicit world model to represent experience, and employs
bounded predictive planning to choose what to learn next.

This approach is preferable to beginning with a custom neural network, a
neuromorphic implementation, or a new LLM. It offers a practical path to
measurable learning under limited compute, creates reusable capabilities
rather than one-off outputs, and provides clear verification and safety
boundaries.

The project should earn complexity through evidence. First demonstrate
that it can discover and reuse a small skill without an external model.
Then show that accumulated experience improves performance across task
families. Only after those results should ACE expand its world model,
planning horizon, learning mechanisms, or integration with Aether.

**The first concrete milestone is ACE-0 plus one complete CEGIS-based
learning demonstrator.** That milestone will establish whether the
central hypothesis is viable before larger architectural investment.
