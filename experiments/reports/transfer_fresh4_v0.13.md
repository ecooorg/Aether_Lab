# ACE transfer to a held-out family

Learner 0.12.0, seeds [0, 1, 2, 3, 4, 5, 6, 7], held-out tasks: `abs_sorted`, `abs_top3`, `abs_span`, `sum_abs_top3`, `sum_abs_top3_distinct`, `abs_top3_span`.

| start | learned of 6 | actions | candidates | oracle queries | reuse | false acceptance |
|---|---|---|---|---|---|---|
| fresh | 1.000 | 1.000 | 73.6 | 257.0 | 0.000 | 0 |
| experienced | 5.500 | 5.500 | 10374.6 | 1440.5 | 4.500 | 0 |

`experienced` carries the skills and transition statistics of the demonstrator run with the same seed; the held-out tasks are disjoint from it. Raw per-seed values are in `transfer_fresh4_v0.13.json`.

Notes (B1 of the launch plan). The transfer run used `fresh_v4` with `max_actions` raised to 12 so one experiment can cover the family; the conductor
config keeps `max_actions` 2. Five of six tasks name prerequisite skills, so the fresh start cannot begin them by design: the gap measures
that the ledger makes those tasks reachable, not that search got better. Local three-run simulation on a copy of `ace-ledger` (seq 6), seed 0,
`max_actions` 2: run 1 learned `abs_span` via `value_span` and `abs_top3` via `top3_desc`; run 2 learned `abs_top3_span` and `sum_abs_top3`
from the skills stored by run 1; run 3 learned `sum_abs_top3_distinct` via `sum_top3_unique` and `abs_sorted`. The same three runs on an
empty ledger learned only `abs_sorted`. The real conductor runs are recorded in `CHANGELOG.md`.
