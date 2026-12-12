# ACE transfer to a held-out family

Learner 0.7.0, seeds [0, 1, 2, 3, 4, 5, 6, 7], held-out tasks: `count_negatives`, `sum_positives`, `odds_asc`, `count_distinct_evens`, `sum_distinct_negatives`, `span_of_negatives`.

| start | learned of 6 | actions | candidates | oracle queries | reuse | false acceptance |
|---|---|---|---|---|---|---|
| fresh | 5.000 | 7.000 | 112180.9 | 1356.8 | 0.000 | 0 |
| experienced | 5.125 | 6.875 | 78272.8 | 1380.1 | 2.125 | 0 |

`experienced` carries the skills and transition statistics of the demonstrator run with the same seed; the held-out tasks are disjoint from it. Raw per-seed values are in `transfer.json`.
