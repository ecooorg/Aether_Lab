# Aether Lab — work queue

Owner decision 2026-12-26: the only active program is the agent development strategy,
[AGENT_DEVELOPMENT_STRATEGY.md](https://github.com/ecooorg/Aether/blob/main/docs/AGENT_DEVELOPMENT_STRATEGY.md). The twin
experiment was its preparatory stage and is closed. Older packages are in `ecooorg/Aether-data` under
`archive/superseded-docs/`.

Central plan: [Roadmap](https://github.com/ecooorg/Aether/blob/main/AETHER_DEVELOPMENT_ROADMAP.md) (`RM-WORLD`) and
[execution register](https://github.com/ecooorg/Aether/blob/main/AETHER_EXECUTION_REGISTER.json).

## Agent development strategy

The steps of every item (00.1, 00.2, ...) with their proof are in the
[development plan](https://github.com/ecooorg/Aether/blob/main/docs/DEVELOPMENT_PLAN.md).

- [x] WORLD-00: foundation. Here: data pack with licence note, split, interpreter, checker.
- [x] WORLD-01: Solver and Explorer on real sequences. Here: baseline and session reports.
- [ ] WORLD-02: Dreamer, Critic, the board and the first comparison. Here: checks of links, own tasks kept apart from real results, comparisons with and without.
- [ ] WORLD-03: homeostat decides what to do. Here: larger pack with new baselines; comparison of every drive with and without.
- [ ] WORLD-04: seven days alone and the switch-off test. Here: weekly report and switch-off test.
- [ ] WORLD-05: challengers proposed by the agent itself. Here: isolated run of challengers written by the agent.
- [ ] WORLD-06: second world: small open-source functions with tests.
- [ ] WORLD-07: Owner decision on the frozen originals.

## Gates that stay

- The frozen originals are not changed.
- Code of a candidate or challenger runs only in Aether_Lab's isolation.
- `evolution_enabled: false` and `test_evolution_enabled: false` stay; Stage B stays NO-GO.
