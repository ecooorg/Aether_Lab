# Aether Lab — work queue

Owner decision 2026-12-25: the only active program is the twin experiment, described in
[TWIN_EXPERIMENT.md](https://github.com/ecooorg/Aether/blob/main/docs/TWIN_EXPERIMENT.md). Every earlier package
of this queue is retired; the old queue is in `ecooorg/Aether-data` under `archive/superseded-docs/`.

Central plan: [Roadmap](https://github.com/ecooorg/Aether/blob/main/AETHER_DEVELOPMENT_ROADMAP.md) (`RM-TWIN`) and
[execution register](https://github.com/ecooorg/Aether/blob/main/AETHER_EXECUTION_REGISTER.json).

## Twin experiment

- [ ] TWIN-01: build the automatic loop (candidate, exam, promotion, post-check) for both agents on their twins.
- [ ] TWIN-02: run one full round of the loop.
- [ ] TWIN-03: fix the baseline (tag, needs the Owner's authorization) and refresh the four twins.
- [ ] TWIN-04: run 72 hours and compare the twins with the baseline.

## Gates that stay

- Live agent sources are not changed by the experiment.
- Candidate code runs only in Aether_Lab's `siie-behavior-evaluate.yml`.
- `evolution_enabled: false` and `test_evolution_enabled: false` stay; Stage B stays NO-GO.
