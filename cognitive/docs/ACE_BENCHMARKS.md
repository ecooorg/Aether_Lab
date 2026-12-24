# Benchmarks

## Task families

| task | family | what it needs |
|---|---|---|
| `sorted_unique` | list transform | sort and remove duplicates |
| `sum_even` | aggregate | filter then sum |
| `value_span` | aggregate | max minus min (wide search space) |
| `count_above_2` | aggregate | parameterized filter; first example set is ambiguous, so a counterexample is needed |
| `top3_desc` | list transform | sort, reverse, take 3 |
| `sum_top3_unique` | composition | needs the skill `top3_desc`; fails within the small budget without it |

Checkers are written in plain Python and are independent of the DSL.

## Splits and leakage

For each task and seed there are train, validation and holdout splits (holdout is 100 inputs) plus fixed edge cases (empty list,
duplicates, negatives). Splits are deterministic. Any input whose digest appears in the holdout is removed from train and validation.
Tests assert that the digests are disjoint for every task and several seeds. The evaluation split used for scoring is generated from
`90000 + seed` and is separate from the acceptance holdout.

## Systems compared

`ace`, `ace_no_library` (no skill reuse), `ace_no_cegis` (single-shot synthesis from the first examples), `ace_learning_disabled`
(nothing learned), `handwritten` (a plausible fixed guess per task), `memorizer` (stores seen answers), `random_search`
(20000 random programs checked on the same examples).

## Metrics

Task success (exact agreement with the checker on every unseen evaluation input), mean accuracy, false acceptance rate (accepted
but wrong on the evaluation split), skill reuse, candidates searched, oracle queries per learned skill, Brier score.

## Historical baseline result (learner 0.1.0; 5 seeds)

The original artifact records config digest `47bd79807cc2acf820b604ed01fbc8a685059e6f0265aea855d6d86946d1de88`. Its source commit and evaluator commit were not captured, so this is historical benchmark evidence only—not current package status, a release claim or proof of general capability. The narrative and raw per-seed values are preserved in private `ecooorg/Aether-data` under `archive/superseded-docs/Aether_Lab/cognitive/experiments/reports/baseline_v0.1.{md,json}`. ACE recorded 1.000 task success and 0.000 false acceptance; without the library 0.833; without counterexample refinement 0.600; random search 0.667; the others 0.000.

## What the numbers do not show

The tasks are small and synthetic, the DSL was designed with them in mind, and the search space is small enough that random search
sometimes succeeds. Success here means the machinery works and each component contributes. It is not evidence of general learning;
Future evaluations must add harder, held-out task families, and each held-out family must be chosen before looking at results.
The "examples per skill" column counts oracle queries, so it is not comparable between systems that query differently.

## Independence

`tests/integration/test_llm_independence.py` runs the full loop with credentials removed from the environment and sockets disabled,
and statically checks that no module imports a network or LLM library. CI repeats it under `env -i`.
