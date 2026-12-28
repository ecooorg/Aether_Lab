# Tournament of concepts

One bench for prototypes built on different ideas about how knowledge accumulates. It is separate from the champion:
nothing here changes `world/`, a pack or the memory of either half. Status: the bench and two controls exist and are
tested; no prototype is built.

## Why (measured 2026-12-28)

2,000 rows of the encyclopedia that the champion never practised (the development probe of phase 3, pack 2):

| | Rows | Share |
|---|---|---|
| Solved by the champion after 30 sessions (30 false answers) | 176 | 8.8% |
| Known to be writable in language 2 of the world | 237 | 11.8% |
| Known to be writable in language 2 or in language 3 of this folder | 450 | 22.5% |
| A short program is known in some outside language (QSynt, LODA) | 973 | 48.6% |

"Known to be writable" is a lower bound: outside programs were translated and run on all known terms. 174 of the 176 rows
the champion solves are among the 973, so the outside collections miss little of what is within reach. The champion
already solves three quarters of what is proven to be within reach of its language. The translated programs alone reach 169 rows,
108 of them solved by the champion too; if the two were independent, about 275 rows (14%) would be writable in all. They
are not quite independent, so the true number may be higher. Most frequent reasons why an outside program cannot be written in language 2: a loop with two
running values, the search for the k-th number with a property, a memory in the form of a list, a loop inside a loop.

## Language 3

`lang3.py` describes it, `lang3.c` runs it, `reference3.py` is a second interpreter written separately. It adds loops with
two running values, search for the k-th number with a property and loops inside loops. It has no earlier terms and no
lists. Programs are postfix texts in the letters of QSynt (Gauthier and Urban). `Listing` lists short programs without
repeats and is open to every participant, so that ideas are compared and not the speed of code.

## Life and exam

- A life has four parts of equal length. Each part is a new process; only the memory folder (at most 20 MiB) goes on.
- Exams: once with empty memory, then after each part. The exam of round 1 has 2,000 rows in either world.
- Worlds: `sequences` (pack 2) and `blocks` (pack 4). A prototype with a world of its own lives there and sits the same exams.
- Shown are 12 terms, at most three more on request. In practice right or wrong is told, at most twice for a sequence.
  Hidden terms stay in the parent process.
- Time is processor time, corrected for the speed of the machine. First round: 900 s of life, 60 s for an exam.
- Prototypes are written by an assistant and trusted code; the process border keeps terms apart, it is no sandbox. Code or
  data made by a participant is never run as Python.

## Measures

| Measure | Meaning |
|---|---|
| `right`, `false_share` | Sure answers right on all known terms; share of sure answers that are not |
| `value_of_memory` | Right after the whole life minus right with empty memory, same time |
| `gain_first_half`, `gain_second_half` | Where in life the gain came |
| `new_solutions` | Rows solved at the end that empty memory did not solve |
| `ideas_over_habit` | Programs named as ideas that turn up in the closed rows and never in practice, minus the same count for programs from a letter statistic of these ideas |

## Rules of round 1 (draft; fixed when the Owner agrees, before the first prototype runs)

1. Each prototype states its main mechanism and its early sign of failure in its module before it runs.
2. Three seeds in each world, with the mechanism and with it switched off (`--without`).
3. **Stays in** when in at least one world, for all three seeds: `value_of_memory` is above 0, the result with the
   mechanism is above the one without it, and at most one sure answer in three is false.
4. **Round 2** takes the four with the most `right`, and one more of those that stay in: the one whose second half
   brought the largest share of its gain.
5. Failed and lost runs are reported like the others. Nobody changes a rule after seeing numbers.
6. Finalists run five seeds on an exam set that no earlier work has read.

## Controls

`chance` draws random programs and remembers what was right; `listing` answers with the shortest listed program that fits and has no
memory. The champion is measured with its own tools on the same rows. One life each, seed 1:

| | `sequences`: right, false | `blocks`: right, false |
|---|---|---|
| `listing` | 20, 21 | 2, 0 |
| `chance`, empty memory and after 900 s | 5, 15 and 5, 14 | not run |
| Champion, language 2, after 30 sessions (about 20 minutes) | 176, 30 | 1,135, 54 |

In `blocks` the champion had 1,193 right after one session, 1,281 after 20 and 1,135 after 30: one run, an observation and
no result.
