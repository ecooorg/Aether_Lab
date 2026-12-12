# Roadmap

Version convention: 0.3.0 now; each documentation or code change bumps by 0.1.

| Stage | State | Evidence in this repository |
|---|---|---|
| ACE-0 Foundation | done locally | DSL, limits, schemas, CI definition, end-to-end demonstrator, rejection of invalid programs, independence test |
| ACE-1 World model | first version | facts with kinds and promotion rules, transition statistics, recorded prediction error |
| ACE-2 Program learning | first version | CEGIS, shrunk counterexamples, skills with holdout evidence |
| ACE-3 Predictive planning | measured, not yet better | explainable utility, hard constraints before ranking. On the six-task demonstrator the utility planner does **not** beat fixed rules (`largest_first` needs 6.0 actions, utility 7.4; `experiments/reports/planner_comparison_v0.3.md`). **Missing:** a harder family where prediction can matter, and calibrated or learned weights |
| ACE-4 Autonomous loop | partial | cycle, ledger, reuse, composition; **missing:** multi-run improvement on a held-out family, failure recovery drills |
| ACE-5 Shadow integration | not started | read-only export format and mapping to Aether structures, risk assessment, owner approval |

## Next tasks

1. **First GitHub runs** (CI, Evaluation, Experiment with finalize) and fix what they reveal. Recommended first because workflows are the
   only untested layer.
2. **ACE-3 follow-up:** the baseline is measured (0.3.0). Next: a task set where small budgets often fail so that prediction can matter, then calibrate the utility weights on a separate set of seeds and re-compare on held-out seeds.
3. **Harder held-out task family** decided before looking at results (for example two-argument or string-like tasks); needed before any claim of learning beyond the demonstrator.
4. **Reuse boundary check** with `Aether_Reverse`: read `prediction.py`, `planner.py`, `evidence.py` interfaces and write the real field mapping.

## Stop conditions

Do not start ACE-5 until ACE-4 shows improvement from accumulated experience on a held-out family without leakage. Do not integrate
with production without explicit owner approval; production autonomy settings are never changed from this repository.
