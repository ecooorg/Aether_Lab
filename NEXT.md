# Aether Lab — work queue

Owner decisions of 2026-12-26 and 2026-12-28: the only active program is the agent development strategy,
[AGENT_DEVELOPMENT_STRATEGY.md](https://github.com/ecooorg/Aether/blob/main/docs/AGENT_DEVELOPMENT_STRATEGY.md). Development of the
champion is paused; new concepts compete in the
[tournament](https://github.com/ecooorg/Aether_Lab/blob/main/tournament/README.md) of Aether_Lab. Older packages are in
`ecooorg/Aether-data` under `archive/superseded-docs/`.

Central plan: [Roadmap](https://github.com/ecooorg/Aether/blob/main/AETHER_DEVELOPMENT_ROADMAP.md) (`RM-WORLD`) and
[execution register](https://github.com/ecooorg/Aether/blob/main/AETHER_EXECUTION_REGISTER.json).

## Agent development strategy

What is under way and next is in the [development plan](https://github.com/ecooorg/Aether/blob/main/docs/DEVELOPMENT_PLAN.md), what was
finished in the [results](https://github.com/ecooorg/Aether/blob/main/docs/RESULTS.md).

- [x] WORLD-00: foundation. Here: data pack with licence note, split, interpreter, checker.
- [x] WORLD-01: Solver and Explorer on real sequences. Here: baseline and session reports.
- [x] WORLD-02: Dreamer, Critic, the board and the first comparison. Here: checks of links, own tasks kept apart from real results, comparisons with and without.
- [ ] WORLD-03: a source of growth, sought by the tournament of prototypes (step 03.30); then a homeostat that decides what to do. Here: the bench, the prototypes and the rounds of the tournament.
- [ ] WORLD-04: seven days alone and the switch-off test. Here: weekly report and switch-off test.
- [ ] WORLD-05: challengers proposed by the agent itself. Here: isolated run of challengers written by the agent.
- [ ] WORLD-06: second world: small open-source functions with tests.
- [ ] WORLD-07: Owner decision on the frozen originals.

## Gates that stay

- The frozen originals are not changed.
- Code of a candidate or challenger runs only in Aether_Lab's isolation.
- `evolution_enabled: false` and `test_evolution_enabled: false` stay; Stage B stays NO-GO.
