# ACE transfer to a held-out family

Learner 0.5.0, seeds [0, 1, 2, 3, 4, 5, 6, 7], held-out tasks: `count_distinct`, `sum_negatives`, `second_largest_distinct`, `sum_top2_unique`, `span_of_evens`, `evens_desc`.

| start | learned of 6 | actions | candidates | oracle queries | reuse | false acceptance |
|---|---|---|---|---|---|---|
| fresh | 3.000 | 9.000 | 244228.8 | 803.0 | 0.000 | 0 |
| experienced | 4.000 | 8.000 | 167102.1 | 1072.5 | 1.000 | 0 |

`experienced` carries the skills and transition statistics of the demonstrator run with the same seed; the held-out tasks are disjoint from it. Raw per-seed values are in `transfer.json`.
