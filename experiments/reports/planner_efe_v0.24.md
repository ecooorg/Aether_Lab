# Planner comparison with expected free energy (ACE 0.24.0)

First data point for launch-plan item E6 ("does the forecast help"). Planners: `utility` (weighted sum, default
weights), `efe` (pragmatic + exact epistemic value, idea from the owner's ACAW prototype), `cheapest_first`,
`largest_first`. Same tasks, constraints, learner and seeds 1-6, empty start (`run_planner_comparison`).

| config | planner | mean tasks learned | mean candidates |
|---|---|---|---|
| experience_v2 | utility | 15.0 | 360336 |
| experience_v2 | efe | 15.3 | 312169 |
| experience_v2 | cheapest_first | 16.0 | 260716 |
| experience_v2 | largest_first | 16.0 | 197383 |
| fresh_v5 | utility / efe | 1.83 | 16021 |
| fresh_v5 | largest_first | 2.0 | 18658 |
| fresh_v4 | all four | 1.0 | 73 |

Reading: `efe` beats `utility` (13% fewer candidates, slightly more learned) but neither model-based planner beats the
fixed rules on `experience_v2`; on `fresh_v4`/`fresh_v5` the action limit stops all planners alike. Not significant
(6 seeds); the full E6 review uses the unattended ledger. The conducted experiment keeps `utility` until then.
