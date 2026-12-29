# Architecture of Aether Lab

The Lab is the world and the neutral judge. This document says what lives where and which part may see what. The contracts
themselves are in ecooorg/Aether: [world](https://github.com/ecooorg/Aether/blob/main/docs/WORLD_SPECIFICATION.md),
[comparison](https://github.com/ecooorg/Aether/blob/main/docs/EVALUATION_PROTOCOL.md),
[agent and session](https://github.com/ecooorg/Aether/blob/main/docs/UNITED_AGENT_ARCHITECTURE.md).

## Parts in use

| Part | What it does | Started by |
|---|---|---|
| `world/` | Language 2, packs, checker, sessions and comparisons of the champion | `world-session.yml`, `world-compare.yml`; the champion is paused since 2026-12-28 |
| [`tournament/`](../tournament/README.md) | Bench, language 3 and the prototypes that compete | `tournament.yml` |
| `ops/store.py` | The only way to the private stores in `Aether-data`; refuses to overwrite a store that changed and stops at 500 MiB | the jobs above |

## Trust zones

| Zone | May | Never |
|---|---|---|
| `prepare` and judging jobs | read the private packs with hidden terms | load code of an agent or prototype |
| Job that runs an agent, challenger or prototype | see the shown terms, answers to its questions and verdicts on practice | hold a secret, reach the network, see a hidden term |
| Storing job | write totals, boards and outcomes to `Aether-data` | run agent code |

Every claimed solution is run again by the Lab's own interpreter; a result sent by an agent is never trusted. The process border in
the tournament keeps terms apart. It is no sandbox for hostile code: prototypes are written by the assistant and are trusted code.

## Retired code

The retired research rounds (`polygon/`), the Arena (`ops/arena/`), ACE (`cognitive/`) and the closed prototypes are in private
`Aether-data` under `archive/retired-code/`, with their tests (moved 2026-12-29 on the Owner's instruction). `polygon/` keeps only the
shared synchronization contract `self_improvement_outcomes.py` and `evidence.py`, which enforces it. The former exam of the twin copies is under
`archive/twin-stage-2026-12-26/`.
