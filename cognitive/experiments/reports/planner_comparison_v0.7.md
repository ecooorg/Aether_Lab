# ACE planner comparison

Learner 0.7.0, seeds [0, 1, 2, 3, 4, 5, 6, 7], config `d7e39e63e50b`.

| planner | all learned | actions to all learned | candidates/run | oracle queries/run | learned/run |
|---|---|---|---|---|---|
| utility | 1.000 | 7.375 | 91290.000 | 1616.375 | 6.000 |
| cheapest_first | 1.000 | 7.250 | 86235.750 | 1616.000 | 6.000 |
| largest_first | 1.000 | 6.000 | 61235.750 | 1591.750 | 6.000 |

Same learner, constraints and seeds; only the choice of the next action differs. Raw values are in `planner_comparison.json`.
