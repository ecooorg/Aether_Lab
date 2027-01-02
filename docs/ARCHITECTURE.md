# Architecture of Aether Lab

The Lab holds the islands on which the agent of the seven goals grows and is judged
([architecture of the agent](https://github.com/ecooorg/Aether/blob/main/docs/AGENT_ARCHITECTURE.md)). It also keeps the world and the judge of the closed line of
number sequences. This document says what lives where and which part may see what. The contracts of the closed line that comments
in its code name (`WORLD_SPECIFICATION`, `EVALUATION_PROTOCOL`, `UNITED_AGENT_ARCHITECTURE`, `AUTONOMY_AND_SELF`) are kept in
private `Aether-data` (`archive/documentation-cleanup/2026-12-29/Aether/docs/`).

## Parts in use

| Part | What it does | Started by |
|---|---|---|
| [`agent/`](../agent/README.md) | The home of the agent: generation, core, history. No judge, no world | `python -m island.trial --learners aether` |
| [`island/`](../island/README.md) | **The main work.** Islands with unknown laws, their judge, the learners and the workshop of ideas | `island.yml`, up to 12 machines |
| `world/` | Closed line, kept working: language 2, packs, checker, sessions and comparisons of the champion | `world-session.yml`, `world-compare.yml` |
| [`tournament/`](../tournament/README.md) | Closed line, kept working: bench, language 3 and the prototypes | `tournament.yml`, `relay.yml`; its tests in `tournament-tests.yml` |
| `ops/store.py` | The only way to the private stores in `Aether-data`; refuses to overwrite a store that changed and stops at 1024 MiB (50 MiB a file) | the jobs above |

## Trust zones

On the island the agent gets only what `Island.senses` gives it; learners may not import the laws (checked by a test), no secret reaches a life, and only a
job that runs no learner writes to `Aether-data`. The table is about the closed line:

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
