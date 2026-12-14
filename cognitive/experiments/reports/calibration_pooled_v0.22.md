# Prediction calibration: pooled priors (0.22.0)

Replay of the 154 prediction records in `ace-ledger` seq 23 (`world_model.json`), each predicted from the records before it
(family from the task registry, including generated tasks):

| model | Brier | distinct predictions |
|---|---|---|
| 0.21 (`family` and `task` keyed by the full action `learn:<task>:<tier>`) | 0.2500 | 1 (always 0.5) |
| constant overall success rate 0.649 (hindsight, not available online) | 0.2278 | 1 |
| 0.22 (pooled `<kind>:<tier>` over all families -> family -> task) | 0.1982 | 132 |

Why 0.5: the action key names its task, so a new task never matched a stored family cell. Signals the pooled prior picks up:
small tier 0.74 vs large tier 0.31 success; generated depth 2: 0.84, depth 3: 0.57, depth 4: 0.31. One replay, one ledger, no
held-out period; the next conductor runs give the first online numbers (`calibration` in each experiment record).
Local run on seq 33 (family `g34`): the three tasks predicted 0.88 were learned, the six predicted 0.14-0.59 were not.
