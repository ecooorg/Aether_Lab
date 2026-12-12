# ACE utility-weight calibration

Learner 0.9.0, config `cf3de14389bf`; weights chosen on seeds [100, 101, 102, 103, 104, 105] only (24 grid points); evaluated on disjoint seeds [0, 1, 2, 3, 4, 5, 6, 7].

Chosen weights: `{'information': 0.0, 'growth': 0.0, 'cost': 1.0, 'risk': 1.0}` (train mean actions 9.333).

| planner | mean actions | mean candidates | all learned |
|---|---|---|---|
| utility_default | 9.0 | 70561.1 | 0.5 |
| utility_calibrated | 9.0 | 70595.9 | 0.5 |
| largest_first | 6.0 | 59406.8 | 0.5 |
| cheapest_first | 9.0 | 68406.8 | 0.5 |

Raw grid values are in `calibration.json`.
