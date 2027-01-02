# The Aether agent

The one agent that evolution by generations replaces
([plan](https://github.com/ecooorg/Aether/blob/main/docs/DEVELOPMENT_PLAN.md), section 6). Created on 31.12.2026 at the Owner's word.

| What | Where |
| --- | --- |
| Generation, core and switches | `passport.json` |
| Code of this generation | the files `passport.json` names, at its `code.commit` (`git show <commit>:<file>`) |
| Settings grown in childhood | the files under `settings` |
| Replacements, one entry per generation | `history.json` |
| Memory from life to life | `memory/`: empty, nothing is carried yet |
| Network | the reader, `island/reader.npz` (taught outside the agent on made-up worlds); the older intuition network is not part of it |

`python -m island.trial --learners aether ...` lives the agent of the passport. The record names its switches, not `aether`.

**Not inside, on purpose:** the judge, the worlds and their laws (`island/judge.py`, `world.py`, `physics.py`). An agent that
improves itself must not be able to change its own exam.

The code has not been moved here. It stays in `island/`, where candidates are built beside it, so that there are no two copies;
the commit in the passport pins what this generation is. A change of `passport.json` is made only by the rule of generations.
