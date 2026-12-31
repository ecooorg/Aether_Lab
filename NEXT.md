# Aether Lab — where the work is written down

Tasks and their state have one source for all repositories, [`AETHER_PROGRESS.json`](https://github.com/ecooorg/Aether/blob/main/AETHER_PROGRESS.json); the stages and their order are in the
[development plan](https://github.com/ecooorg/Aether/blob/main/docs/DEVELOPMENT_PLAN.md). This file keeps no list of its own.

## Work

The agent of the seven goals grows and is judged here, in [island/](island/README.md). `world/` and `tournament/` belong to the closed line of number sequences and
are only kept working.

## Gates that stay

- The frozen originals are not changed.
- Code of a candidate or challenger runs only in Aether_Lab's isolation.
- `evolution_enabled: false` and `test_evolution_enabled: false` stay; Stage B stays NO-GO. These are
  the flags of the frozen originals; the agent of the seven goals evolves by generations (development plan, section 6).
