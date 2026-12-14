# Learning protocol

## From experience to a trusted skill

1. **Task.** A task has a name, family, an input type, a checker (the oracle), and optional prerequisite skills.
2. **Examples.** Start with a few seeded training inputs. Their outputs come from the checker.
3. **Synthesis.** Enumerate programs by size, prune programs that behave identically on the examples, return the smallest match.
   Library skills are available as unary operations, which is how a composition task becomes small.
4. **Counterexample.** Test the candidate against the checker on a pool of structured and random inputs. A failing input is shrunk to
   a minimal one and added to the examples; the counterexample is kept as evidence.
5. **Repeat** until no counterexample is found, the budget of candidate programs is used up (`status=budget`), or the search space is
   exhausted. Budget exhaustion is reported as a failure and recorded as a fact so the planner does not retry the same budget.
6. **Acceptance.** The converged program is judged on a holdout of at least 100 inputs that were never used for training, with
   accuracy 1.0, no open counterexample, a step cost within the limit, and a type that matches the task.
7. **Skill.** Accepted programs become a skill with a version, dependencies, preconditions (maximum length 12, values in [-9, 9]),
   and evidence: holdout size and accuracy, counterexamples, candidates searched, the code SHA.
8. **Ledger.** The experiment produces a *delta*. A separate trusted step re-verifies every skill from scratch and only then appends
   a hash-chained entry. The experiment never writes the ledger.

## What counts as learning

A skill counts only if it is correct on unseen inputs, was found by search rather than copied, and passes independent re-verification.
Storing answers does not count: the `memorizer` baseline scores 0.0.

## Reuse and failure

Preconditions are checked before a skill is applied; outside them the skill refuses rather than guess. A skill that fails
re-verification is not registered. A failed attempt still updates the world model (success statistics, prediction error, exhausted
budget), which is how failures change later plans.

## Determinism

All choices are functions of the seed, the config and the ledger head. `reproduce` re-runs a recorded experiment and compares the
result digest; it refuses if the config or ledger head differs.
