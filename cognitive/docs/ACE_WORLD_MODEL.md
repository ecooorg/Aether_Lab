# World model

The world model is explicit data, not weights. It answers two questions: what does ACE hold to be true about tasks, and how do its
own actions tend to turn out.

## Facts

A `Fact` has a key, a kind, a value, a confidence in [0, 1] and evidence. Kinds:

| kind | meaning | rule |
|---|---|---|
| `observed` | measured directly | needs evidence, confidence may be 1.0 |
| `inferred` | derived from observations | needs evidence |
| `hypothesis` | a guess | evidence optional, never treated as true |
| `prediction` | what ACE expects before acting | compared with the outcome afterwards |
| `counterexample` | an input that broke a candidate | kept as evidence |

A hypothesis cannot silently become an observation: replacing it with `observed` is refused; it must pass through `inferred`
with evidence. This is the "observations are distinguished from hypotheses and predictions" requirement of ACE-1.

## Transitions

For each (task, family, action) cell the model keeps success and failure counts. The estimate is a Beta mean with a hierarchical
prior: a task with no history borrows from its family (prior strength 2), a family with no history starts at 0.5. Every action
records predicted probability, outcome and error. `calibration()` returns the count, Brier score and a reliability table.

## Constraints

Hard constraints are predicates over an action context, checked before any scoring: `budget_within_limit`, `known_task`,
`prerequisites_verified`, `no_repeat_of_exhausted_budget`. A predicate that raises (missing key) counts as violated: the check fails
closed.

## Uncertainty

`information_gain_proxy` is high when a cell has little evidence and falls as counts grow; the planner uses it as the information term.

## Limits

The statistics are only as good as the task families they come from. With six tasks the calibration numbers are a smoke test, not
evidence of predictive skill.
