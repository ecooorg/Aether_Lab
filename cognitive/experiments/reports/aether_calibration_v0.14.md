# B4 / H5 shadow: ACE transition model against Aether's outcome predictor

Input: Aether H1 archive `aether/state/test_evolution_trial.json` at `Aether_Reverse` `13962cc` (136 archived attempts, 42 scored:
attempts with `features`, never the first). Both models are scored walk-forward on the same set (each attempt predicted from the
earlier ones only). ACE: `python -m ace.shadow.aether_calibration` (context = target, family = metric id, success = `test_validated`).
Aether: `aether.core.outcome_predictor.walk_forward` on the same `attempt_history`.

| model | Brier (lower is better) |
|---|---|
| ACE `Transitions` (task -> family -> Beta(1,1), prior strength 2) | 0.0961 |
| Aether `outcome_predictor` (pair -> target -> global rate, prior strength 2) | 0.1332 |
| base: running global validation rate | 0.5489 |

Limits: 36 of the 42 scored attempts share one pair (`src/analysis-source.ts`, M-05), so the difference mostly reflects how fast
each model adapts on that pair (ACE's family prior is the metric's own rate; Aether's is the global rate, which includes the early
failing attempts). It is one archive, no held-out period, no repeated sampling. Shadow only: nothing reads this in production, and
any use needs the owner's approval (H5).
