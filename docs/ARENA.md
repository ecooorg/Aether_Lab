# Twin exam (Arena)

The only active program is the [twin experiment](https://github.com/ecooorg/Aether/blob/main/docs/TWIN_EXPERIMENT.md).
The earlier Arena rounds, the continuity monitor and the `arena_target` directory are retired.

## Lanes

Four independent lanes: Genesis to `twin_genesis/`, Genesis to `twin_revers/`, Reverse to `twin_genesis/` and
Reverse to `twin_revers/`. Each agent keeps its own mechanism; the Lab only judges.

## Exam

`siie-behavior-evaluate.yml` runs candidate code in a disposable container without network, secrets or write
access, after an isolation probe (Owner decision, 2026-12-24). The exam `agent-exam-v2` (`ops/siie/behavior.py`)
judges the whole agent through fixed entry points on tasks drawn anew for every run: Genesis solves hidden list
problems and selects parents, Reverse chooses tasks and forecasts outcomes. What needs a model call is not covered.
One verdict per candidate tree.

## Post-check

A promotion stays `pending` until the Lab has checked that the twin holds exactly the judged candidate and that no
component is worse than before on newly drawn tasks. A failed or missing check (48 hours) undoes the promotion.
`siie-post-check-watch.yml` is started by hand until the automatic loop is built.
