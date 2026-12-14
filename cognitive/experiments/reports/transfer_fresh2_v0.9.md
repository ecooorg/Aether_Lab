# ACE transfer to a held-out family

Learner 0.9.0, seeds [0, 1, 2, 3, 4, 5, 6, 7], held-out tasks: `count_odd`, `count_distinct_negatives`, `evens_asc`, `sum_distinct_positives`, `span_of_positives`, `sum_of_odds`.

| start | learned of 6 | actions | candidates | oracle queries | reuse | false acceptance |
|---|---|---|---|---|---|---|
| fresh | 4.000 | 4.125 | 22931.2 | 1042.6 | 0.000 | 0 |
| experienced | 5.750 | 5.750 | 8995.5 | 1510.9 | 2.750 | 0 |

`experienced` carries the skills and transition statistics of the demonstrator run with the same seed; the held-out tasks are disjoint from it. Raw per-seed values are in `transfer.json`.
