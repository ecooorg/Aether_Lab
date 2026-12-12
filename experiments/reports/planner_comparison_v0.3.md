# ACE planner comparison

Learner 0.3.0, seeds [0, 1, 2, 3, 4, 5, 6, 7], config `47bd79807cc2`.

| planner | all learned | actions to all learned | candidates/run | oracle queries/run | learned/run |
|---|---|---|---|---|---|
| utility | 1.000 | 7.375 | 91291.375 | 1572.875 | 6.000 |
| cheapest_first | 1.000 | 7.250 | 86237.000 | 1572.500 | 6.000 |
| largest_first | 1.000 | 6.000 | 61235.750 | 1560.500 | 6.000 |

Same learner, constraints and seeds; only the choice of the next action differs. Raw values are in `planner_comparison.json`.
