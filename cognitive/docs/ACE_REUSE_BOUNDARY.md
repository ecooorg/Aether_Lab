# ACE reuse boundary with production Aether (B3)

Read-only field mapping of ACE onto `Aether_Reverse` `aether/core/prediction.py`, `planner.py` and `evidence.py` (read at `13962cc`).
ACE never imports production code and production never imports ACE; the only crossing is a copied state file read by
`ace.shadow.*` (B4). Nothing below is wired anywhere.

| ACE | Aether | Same meaning? | Boundary |
|---|---|---|---|
| `Transitions.predict(task, family, action).p_success` (Beta, task -> family prior) | `outcome_predictor.predict(...).p_validated` (pair -> target -> global) | yes: probability of a verified outcome | B4 compares them on the H1 archive; Aether keeps its own |
| `Prediction.variance`, `information_gain_proxy` | `prediction.expected_information_gain(prior_sigma, noise_sigma, samples)` | no: Beta variance of a success rate vs Gaussian gain of a measurement | do not substitute; units differ |
| planner utility terms: progress, information, growth, cost, risk | `planner._priority_components`: staleness, confidence_gap, sti, centrality, cost_efficiency, novelty | partly: `cost` ~ `cost_efficiency`, `information` ~ `confidence_gap` | Aether's planner ranks measurements of graph nodes, ACE ranks learn actions; no shared code |
| `planner/bounded_search` hard constraints first | `planner._trace_eig_shadow` (only when sensitivity/specificity calibrated) | no | Aether's EIG stays shadow and needs calibrated accuracy |
| fact kinds observed / inferred / hypothesis / prediction / counterexample | evidence classes E0-E4 with `WEIGHTS` E0 0.15 ... E4 0.90, `score_evidence` (quality x freshness x coverage) | no: ACE kinds are provenance, E0-E4 are strength | ACE output is never Aether evidence |
| skill acceptance: 100-case holdout, accuracy 1.0, zero open counterexamples | E4: 7 interleaved pairs, sign test, correctness digest, effect above noise | no | both are acceptance tests of different objects; neither counts for the other |
| hash-chained ledger, `apply_delta` | `evidence.record_evidence`, `check_graph_invariants` | analogous integrity goals | separate stores; no import |

Use: the only candidate for later reuse is the ACE success-rate model as an alternative prior for `outcome_predictor` (B4 result
in `experiments/reports/aether_calibration_v0.14.md`). That would be a production change in the protected ring (`aether/core/`) and
needs the owner's approval; it is not proposed here.
