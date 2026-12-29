# Tournament of concepts

**Since 29.12.2026 the tournament is a side line** ([goals](https://github.com/ecooorg/Aether/blob/main/docs/GOALS.md), section 1):
runs already started are finished and judged by their rules; no new prototype, relay, round or final is started. The check of
the exam (`examcheck.py`) belongs to the main work.

One bench for prototypes built on different ideas about how knowledge accumulates. It is separate from the champion:
nothing here changes `world/`, a pack or the memory of either half. Agreed by the Owner on 2026-12-28: nine participants, a
richer language for all of them, tasks by the rule of PowerPlay, and a measure of initiative.

## The register of prototypes

`register.json` has one entry for every module in `participants/`: the organ of the agent it is for, the part of the goal, what
it is for, what is next, and its status: `counts` (passed its rule), `base` (did not or no longer counts by itself, others are
built on it), `trial`, `rework`, `closed` (did not pass, nothing live uses it), `archived` (closed and moved with its tests to private
`Aether-data`, `archive/retired-code/`; the entry stays so that the idea is not tried again unknowingly), `control` or `shared`. A new prototype gets its
entry, with what it is for, before it is written; `tests/test_register.py` fails without one. A status changes with its
recorded outcome. The map for readers is [Agent map](https://github.com/ecooorg/Aether/blob/main/docs/AGENT_MAP.md).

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
| `initiative` | Result with the participant's own choices of what to study minus the result when chance chooses |

## Participants

| Module | Idea | What accumulates |
|---|---|---|
| `laws` | T1 Conjecture and sceptic | Tested laws that turn a sequence into a simpler one |
| `rules` | T2 Rules that spare work (tested, not proven) | Shapes of programs that never give anything new, and the list left over |
| `language` | T3 Growing language of fixed size | Up to forty words with open places |
| `network` | T4 Small quick network | About 170,000 weights, trained again and again during life |
| `repair` | T5 Repair by the error | Good starting programs and kinds of repair |
| `play` | T6 Teacher and pupil by the rule of PowerPlay | Sequences that do not follow from each other |
| `archive` | T7 Archive of the unlike | One program for each kind of behaviour |
| `experimenter` | T8 Experimenter in a world of devices | Catalogue of parts met before |
| `analogy` | T9 Analogy | Replacements that turned one right program into another |
| `team` | C1 `laws`, `repair` and `archive` on one shared memory | What its members accumulate, from the finds of all |
| `library` | S1 A library written by experience | Up to 1.2 million programs drawn from the habits of right ones |
| `neighbours` | S2 Experience that resembles | Right programs with what their sequences look like |
| `descent` | S3 Descent to the simpler, in two steps | Programs that leave simple remainders |
| `lists` | S4 The language with lists (`lists.c`) | Right programs and their habits |
| `networks` | S5 Three small networks that learned differently | Three networks |
| `rewrite` | S6 A model of which change fits which sequence | Changes between right programs, the model |
| `double` | S7 `repair` with a shorter and a quicker second solution | As `repair`, with second solutions |
| `chance` | Control | Only its trust in answers |

Each module names its main mechanism, its early sign of failure and where it is simpler than the idea it stands for. `common.py`
holds what all share. `workshop.c` is the engine all use, so that ideas are compared and not the speed of code.
`experimenter` lives and is examined only in the world `devices`: 4,000 devices made of 40 hidden parts, 300 others as the
exam. It cannot be ranked against the others by its number of right answers.

## Rules of round 1 (fixed on 2026-12-28 before the first full life)

1. Three seeds in every world a participant lives in, each time full, with its mechanism switched off (`without`), and,
   for those that choose what to study (`laws`, `play`, `archive`, `experimenter`), with chance choosing (`chance`).
2. **Stays in** when in at least one world, for all three seeds: `value_of_memory` is above 0, the full result is above the
   one without the mechanism, and at most one sure answer in three is false.
3. **Round 2** takes the four with the most `right` on `sequences`, unseen rows being the measure of growth, and one more of
   those that stay in: the one whose second half brought the largest share of its gain. `experimenter`, if it stays in, goes on
   in its own world beside them.
4. `initiative` is reported and decides nothing in this round.
5. Failed and lost runs are reported like the others. A life that failed for a mistake in the code is repeated after the
   correction for all arms and seeds of that participant. Nobody changes a rule after seeing numbers.
6. Finalists run five seeds on an exam set that no earlier work has read.

Trials before these rules were fixed: lives of 40 seconds (all) and 200 seconds (`laws`, `rules`), one seed, `sequences`.

## Trial of a combination (fixed on 2026-12-28 before its first full life)

Counted after round 1: participants found far more right answers than they dared to claim (`laws` 100 found, 50 claimed; `repair` 101
and 63). Cause: trust was learned from practice, where easy sequences are closed early and hard ones are answered again and
again. Since then every participant gives itself an exam at the end of each part of life, on 2,000 practice sequences set aside, and
learns its trust there. Answers of round 1 put together reach 142 different rows, 29 of them not solved by the champion.

Lives: `team` full and `without` (same members, same time, nothing shared), and `laws`, `repair`, `archive` alone with the new way to
trust; `sequences` and `blocks`, three seeds, 900 s, exam 60 s. Members were chosen because they stayed in after round 1, whose exam is
the same set of rows; the numbers are therefore for comparison, not a proof on unseen rows.

1. **Combining pays** when the mean of `right` of `team` on `sequences` is at least a tenth above the best single member.
2. **Sharing pays** when `team` full is above `without` for all three seeds in at least one world and not below it on average in the other.
3. An arm with more than one false answer in three counts as failed on that world.
4. If only the first holds, the simple union goes on and the sharing is dropped; if neither holds, the combination is dropped.

Before these rules: lives of 160 to 240 seconds, one seed, on held-out practice rows, not on the exam: 82 right with sharing, 84 without.

Outcome (run 52325510369, no life failed; mean of three seeds, right and false):

| | `sequences` | `blocks` |
|---|---|---|
| `team` | 96.7, 10.7 | 334.7, 15.7 |
| `team`, nothing shared | 96.0, 10.3 | 286.7, 12.3 |
| `laws` alone | 81.3, 11.7 | 178.7, 5.7 |
| `repair` alone | 81.3, 8.7 | 201.3, 3.7 |
| `archive` alone | 32.3, 8.3 | 9.0, 0.0 |

Combining pays (19% above the best member) and sharing pays (`blocks`: above for every seed; `sequences`: no loss, no clear gain). The way to
trust alone lifted `laws` from 50 to 81 and `repair` from 63 to 81, with a smaller share of false answers. The curves are still flat after the
first quarter of a life.

## Why the curves are flat (a diagnosis, started 2026-12-28)

`team` full, both worlds, three seeds, twice: `trial-long-life` lives three times as long (2,700 s) with the same exam, `trial-long-exam`
lives 900 s and has four times as long for an exam (240 s). It decides no place in the tournament. If more life helps by less than a tenth, longer
lives are not the way for round 2; if a longer exam helps by more, the search during an exam is the bottleneck and guidance for it comes first.

First answer (run 52332058585): four times the exam gives 97.3 instead of 96.7 on `sequences` and 342.7 instead of 334.7 on `blocks`. Time in an exam is
not what is missing. Second answer (run 52332054418): a life three times as long gives 97.3 and 338.3. More life is not what is missing either; round 2
with lives ten times as long is put off until an idea is found that goes on growing.

## The second queue (fixed on 2026-12-28 before its first full life)

Seven prototypes, S1 to S7. S1 to S3 answer the diagnosis: what a prototype can reach was the same table of shortest programs for all.
S4 to S7 take up what QSynt (Gauthier and Urban, arXiv 2301.11479 and AITP 2024) reports to have helped; only ideas, none of its programs.
A society of several agents was not built: three lives of `team` together find 123 rows of `sequences`, one alone 120. A market was not built either:
`team` already gives time by yield.

1. Each lives full and `without`, in `sequences` and `blocks`, three seeds, 900 s, exam 60 s: 84 lives.
2. **Stays in** by rule 2 of round 1: in at least one world, for all three seeds, memory helps, full is above `without`, at most one sure answer
   in three is false.
3. **Joins the team** when it stays in and finds, claimed or not, on average at least three rows of either exam that no life of
   `team` in `combination-1` found. The larger team then has to beat 96.7 and 334.7.
4. A mistake in the code is handled by rule 5 of round 1.

Before these rules, on held-out practice rows, one life of 200 s: `library` 77 right, without 67; `neighbours` 45, without 54.

## The line beside the queues (fixed on 2026-12-28 before its first full life)

Planned rounds and queues go on as planned. Beside them one or two new prototypes, P1, P2 and so on, are built at a time from the
newest findings and started as soon as they are ready; the next one is prepared while the last one runs. Each follows rules 1 to 4
of the second queue (full and `without`, both worlds, three seeds, 900 s, exam 60 s: 12 lives each), on the same exam, under the
label `<round>-plus-<n>`; the panel shows its rows beside those of that round. The rules of a prototype are not changed after its
first numbers; a changed idea is a new prototype with a new number. Every one is counted and reported, also those that fail: the
more are tried on one set of rows, the more likely one passes by luck, which is why three seeds are asked for and why the
finalists of rule 6 of round 1 run on rows no earlier work has read.

P1 `compose`: a right program read at the places another one names, `f(g(n))`; no other prototype's table holds that. Before these
rules, on held-out practice rows, one life of 200 s with an exam of 40 s: 10 right, without 6; in 20 rounds on 4,000 practice
rows composition reached 80 rows the table of short programs did not.

P2 `breeding` (fixed on 2026-12-28 before its first full life): `library`, far the best of the second queue, which also takes in
right programs read inside or joined with one another; without = `library` as it is. It takes up `compose`, which failed by itself,
where it can feed a table that lasts.

P3 `chooser` (fixed on 2026-12-28 before its first full life), the first step towards the other two parts of the goal, goals of its
own and knowing what it can: `library` that decides which unsolved sequences practice goes to, by where work lately brought
solutions. Lives full and `chance` (the same work on unsolved sequences drawn at random), both worlds, three seeds, 900 s, exam
60 s: 12 lives. **Its own choice counts** only when full is above `chance` for all three seeds in at least one world and not below
it on average in the other. **Knowing what it can** (decides nothing yet): its forecast, made before trying, has to rank held-out
practice sequences by whether they get solved better than their simplicity does. Before these rules: one life of 250 s, 84 of 2,000
held-out rows solved in an exam of 60 s; ranking score (0.5 is a coin) 0.65 for the forecast, 0.48 for simplicity.

P4 `knower` (fixed on 2026-12-28 before its first full life), the second part of the goal: `library` that learns from its own exams
which sequences it can solve. A participant may offer `forecast(tasks)`; the bench asks for it in every exam before any sequence is
tried and marks it against what was then solved, claimed or not: the chance that a solved sequence is ranked above an unsolved one,
beside the same for simplicity alone. Six lives (full, both worlds, three seeds, 900 s, exam 60 s). **It knows what it can** only
when at the last exam its forecast is at least 0.05 above simplicity for all three seeds in at least one world and not below it on
average in the other.

Outcomes of P2 and P3 (runs 52364329347 and 52368032194, none failed, mean of three seeds): `breeding` is out (`sequences` 101
against 104 for `library` in the same run, `blocks` 430 against 453). `chooser`: its own choice counts: `blocks` 477 against 457 by
chance, above for all three seeds; `sequences` 104 against 101, not above for every seed. `trial-long-library`: three times the life
gives 104 and 488 instead of 100 and 467: the rise slows down there.

P5 `seeker` in a relay (the third part of the goal; asked for by the Owner and fixed on 2026-12-28 before its first link): `chooser`
that sets itself a goal (a group of sequences and a number to solve), holds to it and ends it as reached or given up. One start, and
the lives go on by themselves (`relay.yml`): each link is a life of 2400 s from the memory of the link before, at most 24 links within
a day. Twelve lives: both worlds, three seeds, own goals and, beside them, the same goals on groups drawn by chance. The exam of a
link is the last one of its life. Read after the last link (if fewer than 20 ran, by quarters instead of six links):

1. **It goes on by itself** when 20 links or more ran with nothing done from outside.
2. **It still finds new things late** when, with own goals, the mean exam of the last six links is at least 3 in a hundred above that
   of links 7 to 12 for all three seeds of a world. The library holds at most 1.2 million programs, which may end its growth.
3. **Its own goals count** only when the mean of the last six links is above that of goals by chance for all three seeds in at least
   one world and not below it on average in the other.

Goals set, reached and given up are told in the report of every part. The Owner stops a relay with a file `tournament/relay.stop`.

**Read on 2026-12-29 after link 24:** 1 holds (24 links); 2 fails (no seed grew by more than 0.8%); 3 holds narrowly (`blocks` above in
all three seeds, `sequences` equal on the mean). Numbers: [Aether results](https://github.com/ecooorg/Aether/blob/main/docs/RESULTS.md), section 26.

P6 `aimer` (fixed on 2026-12-28 before its first full life), the second part of the goal steering the third: `seeker` whose own goals
go where its forecast of itself, learned from its own exams, is highest. Twelve lives (full and without, both worlds, three seeds,
900 s, exam 60 s); without is `seeker` as it is. **Steering by the forecast counts** only when the last exam of full is above that of
without for all three seeds in at least one world and not below it on average in the other.

P7 `sifter` (fixed on 2026-12-28 before its first full life, after `aimer` did not count): the model of itself is used to leave out, not
to aim: the third of the unsolved sequences it believes in least gets no practice. Same twelve lives and the same rule as P6, against
`seeker` as it is.

Outcome of P6 (run 52393605305, none failed, mean of three seeds): `aimer` does not count: `sequences` 100 against 104 without,
`blocks` 465 against 459 and not above in every seed.

C3 `team3` (fixed on 2026-12-29 before its first full life; the second round of teams): `team2` whose library member sets goals of its
own as `seeker` does. Twelve lives (full and without, both worlds, three seeds, 900 s, exam 60 s); without is `team2` as it is.
**Goals help the team** only when the last exam of full is above that of without for all three seeds in at least one world and not
below it on average in the other.

Outcome of P7 (run 52404254952, none failed, mean of three seeds): `sifter` does not count: `sequences` 104 against 100 without (not
in every seed), `blocks` 460 against 493. The forecast has twice failed to steer practice.

P8 `renewer` (fixed on 2026-12-29 before its first full life, after the libraries of the relay stopped at their limit): a full library
drops a tenth of its drawn programs that fit nothing and were never right, and grows again. Twelve lives (full and without, both
worlds, three seeds, 900 s, exam 60 s); without is the same library, half the usual limit, that stops when full. **Renewing counts**
only when the last exam of full is above that of without for all three seeds in at least one world and not below it on average in the
other.

Outcome of C3 (run 52415312939, none failed, mean of three seeds): goals do not help the team: `sequences` 114 against 116 for
`team2`, `blocks` 512 against 510, above in no world for every seed.

P9 `pruner` (fixed on 2026-12-29 before its first full life, after `renewer`): a full library drops the longest of its programs of no
use instead of any of them. Same lives, same comparison and same rule as P8.

Outcome of P8 (run 52423402671, none failed, mean of three seeds): `renewer` does not count: `blocks` 387 against 361, above in every
seed, but `sequences` 97 against 99.

Outcome of P9 (run 52431252328, none failed, mean of three seeds): pruning counts: `blocks` 447 against 363 and `sequences` 103
against 98, above in every seed of both worlds.

P10 `gardener` (fixed on 2026-12-29 before its first full life): `seeker` with the pruning of P9 at the same half limit. Same lives, same
comparison and same rule as P8, against `seeker` with the same limit that stops when full.

Outcome of P10 (run 52439003474, none failed, mean of three seeds): goals with pruning count: `blocks` 469 against 374 and `sequences`
102 against 95, above in every seed of both worlds.

P11 `orchard` (fixed on 2026-12-29 before its first full life): `gardener` at the limit of `library`. Twelve lives of 2,700 s (exam 60 s),
against `seeker` at the same limit, which stops when full; same rule as P8.

Outcome of P11 (run 52448123720, none failed, mean of three seeds): pruning at the full size does not count: `blocks` 543 against 481,
above in every seed, but `sequences` 104 against 105.

P12, long lives of `gardener` (fixed on 2026-12-29 before they start): the pruned half-size library of P10 against the full-size library that
stops, in lives of 2,700 s. Six lives of `gardener` (full arm, both worlds, three seeds, exam 60 s), compared with the without lives of
run 52448123720, which ran under the same settings and seeds; same rule as P8.

Improved after the night (approved by the Owner, rules fixed on 2026-12-29 before their first full lives):

- P13 `thinner`, after `orchard`: any program of no use may be dropped, the longer the more likely. Six lives of 2,700 s (full arm,
  both worlds, three seeds, exam 60 s) against the without lives of run 52448123720; same rule as P8.
- P14 `frontier`, after `aimer` and `sifter`: goals go where the forecast of itself is least sure. Twelve lives and the rule of P6,
  against `seeker`.
- C4 `team4`, after `team3`: `descent` practises on the goal of the member that sets goals first. Twelve lives against `team2`; same
  rule as C3.

A second relay (approved by the Owner on 2026-12-29), fixed before its first link: `gardener`, full and without, both worlds, three
seeds, links of 900 s as the first relay, started after the first relay ends, up to 24 links. It is read after the last link and needs
at least 20. **Growth goes on** when in one world, for all three seeds, the mean of the last six links of full is at least 3% above the
mean of its links 3 to 8, and in neither world the mean of the last six links of full is below that of without.

## The second queue and the line beside it: outcome

Run 52345482458, 84 lives, none failed; mean of three seeds, right answers of `sequences` and `blocks`. Stay in: `library` (100.3 and
467.3, without 80.3 and 220.7), `descent` (`blocks` 193.0, without 128.7), `lists` (`sequences` 75.7, without 67.0). Each of the
three also finds at least three rows `team` had not, so all three join. `neighbours`, `networks`, `rewrite` and `double` do not
stay in. `library` alone is above `team` (96.7 and 334.7) and its `blocks` still rise at the end of a life (the first
seed: 331, 402, 432, 457 after the four quarters). `compose` (run 52351937274, 12 lives) neither stays in (19.3 and 2.0, without
8.0 and 1.7) nor finds a row `team` had not.

## The larger team (fixed on 2026-12-28 before its first full life)

C2 `team2`: the members of `team` and `library`, `descent`, `lists`; in an exam time goes by the yield of each member in life. 12
lives as for `team`: full and `without`, both worlds, three seeds, 900 s, exam 60 s.

1. It has to beat `team`: above 96.7 on `sequences` and above 334.7 on `blocks`.
2. **Combining pays** only when `sequences` are a tenth above the best member alone, `library`: at least 110.4.
3. **Sharing pays** and the limit of false answers as in the trial of a combination.
4. If rule 2 fails, the best single prototype goes on rather than the team.

Before these rules: one life of 200 s on held-out practice rows, to see that it runs; the number decides nothing.

`trial-long-library` (decides nothing): `library` alone lives 2,700 s, both worlds, three seeds, to see how far its curve rises.

C4, run 52459365356: the lives of `without` ended at once on a fault in `team4` (it asked the plain keeper of the library
for a goal). The fault was fixed on 2026-12-29 and only the lives of `without` run again (`combination-4-again`); the lives of
full are those of the first run, whose code the fix does not change. The rules stay.

Outcome of P12, P13 and P14 (runs 52457919564, 52459360556 and 52459362999, none failed, mean of three seeds; P12 and P13
against the without lives of run 52448123720, `sequences` 105, `blocks` 481):
P12, long lives of `gardener`, does not count: `sequences` 98, `blocks` 475.
P13 `thinner` counts: `blocks` 515, above in all three seeds; `sequences` 105.7 against 105.0, not below on average.
P14 `frontier` does not count: `sequences` 99 against 102 for `seeker`, `blocks` 453 against 465.

## Three more ways of knowing what it can (fixed on 2026-12-29 before their first full life)

`knower` passed (a forecast before solving that ranks better than shortness). Three prototypes try to know more, 12 lives
each: full and `without`, both worlds, seeds 1 to 3, 900 s, exam 60 s. `without` is what each of them started from.

- P15 `kin`: the forecast is the share solved among the 60 cases of its own exams that look most alike; `without` is
  `knower`.
- P16 `relatives`: `knower` that also looks whether a known program gives the first 10 to 12 terms, or the differences,
  sums or tail of the sequence; `without` is `knower`.
- P17 `doubter`: which of its answers to claim is judged also by how many other fitting programs agree on the next terms;
  `without` is `library`.

**A forecast counts** (P15, P16) when in the last exam of each life its ranking score (0.5 is a coin) is at least 0.02 above
that of `without` for all three seeds in at least one world and not below `without` on average in the other.

**Knowing when it is right counts** (P17) when in one world, for all three seeds, the share of false claims is at least a
quarter lower than without and right claims are at least 95% of those without, and in the other world the share of false
claims is on average no higher.

Outcome of P15 and P16 (runs 52463002767 and 52463005346, none failed; ranking score of the forecast at the last exam,
mean of three seeds): P15 `kin` counts: `blocks` 0.70 against 0.61 for `knower`, above by at least 0.02 in all three
seeds; `sequences` 0.70 against 0.64. P16 `relatives` does not count: `blocks` 0.61 against 0.62, `sequences` 0.67 against
0.63, not by 0.02 in every seed.

Outcome of P17 and P19 to P21 (runs 52463007939 and 52466950287 to 52466956416): **not read yet, the controls were
wrong.** `without` of `doubter` gave itself its exam with the other arm, and `without` of `handbook` is the table of the
shortest programs, not `library` as the rule says. Run again: `without` of `doubter` (`second-queue-1-plus-23`) and
`library` itself as the control of the handbooks (`plus-24`). The lives of full stay, the rules stay.

Outcome of P17 and P19 to P21 with the right controls (`plus-23`, `plus-24`, none failed; mean of three seeds). P19 to P21 counts:
**`handbook` counts**: `sequences` 104.7 against 94.7 for `library`, above in all three seeds; `blocks` 478 against 472, not below on
average. `tutored` does not count over `advised` (`sequences` 105 against 102, `blocks` 467 against 458, not above in every seed).
P17 **`doubter` does not count**: right answers are higher (`sequences` 119 against 103, `blocks` 473 against 456), but the share of
false claims is not a quarter lower (`sequences` 0.25 against 0.16). Back to rework, as are `advised` and `tutored`.

P18 (runs 52466323173, 52466325600, 52466328048): `granary` 105 `sequences`, 481 `blocks`; 3 of 6 lives of `granary3`
and all of `granary5` ended over time or memory. Sent back for rework: the sizes are not compared until they live.

C4 (runs 52459365356, 52464603591): `team4` does not count: `sequences` 117 against 115 and `blocks` 504 against 504
for `team2`, not above in every seed.

## The big base (fixed on 2026-12-29 before its first full life)

The Owner asked whether ready solutions for as many cases as possible would make the agent better, and allowed memory up
to 100 MiB for the prototypes of this trial (named in `bench.ROOM`). P18: `granary` (1.2 million programs), `granary3`
(3 million), `granary5` (5 million), alike in all else. Full only, both worlds, seeds 1 to 3, 900 s, exam 60 s. The
shortest programs alone are no fair control at these sizes, since listing them anew each sitting eats the sitting, so the
sizes are compared with each other.

**A bigger base pays** when in the last exam right answers of `granary3` or `granary5` are above those of `granary` for
all three seeds in at least one world and not below on average in the other, with a false share no more than a tenth
higher. If neither is, the base is not made bigger. A life that fails counts against its size.

## A handbook of decisions (fixed on 2026-12-29 before its first full life)

The Owner's idea: the agent meets few kinds of decisions and can carry what is best in each, taught both by its own lives
and by a stronger model. First decision: which way to search next. P19 `advised` has the handbook from a teacher (a rule
the assistant wrote beforehand, in `handbook.advice`), P20 `handbook` learns it from its own lives, P21 `tutored`
starts with the teacher's and learns. No model is called while the agent runs. Both worlds, seeds 1 to 3, 900 s, exam
60 s; full for all three, `without` (which is `library`) once, with `handbook`.

**A handbook counts** when in the last exam its right answers are above `without` for all three seeds in at least one
world and not below on average in the other. **Learning on top of teaching counts** when `tutored` is above `advised`
in the same way.

## Running it

`.github/workflows/tournament.yml` runs up to 256 lives side by side: `prepare` and `judge` read the private packs and run no
participant; `live` has no secret, no network and no term that the exam hides. Outcomes are kept in the private store
`lab/tournament/` of Aether-data. On one machine: `python -m tournament.bench run`.

## Controls before round 1

An earlier `chance` without the shared engine and a plain list of short programs without memory (`listing`), one life, seed 1, and
the champion measured with its own tools on the same rows:

| | `sequences`: right, false | `blocks`: right, false |
|---|---|---|
| `listing` | 20, 21 | 2, 0 |
| Earlier `chance`, empty memory and after 900 s | 5, 15 and 5, 14 | not run |
| Champion, language 2, after 30 sessions (about 20 minutes) | 176, 30 | 1,135, 54 |

## Check of the exam, result (29.12.2026)

| Copy | What was done to it | Right, seeds 1-3 | Mean | Below the reference | False share, % | Flagged |
| --- | --- | --- | --- | --- | --- | --- |
| exam0 | reference | 105, 103, 108 | 105.3 | - | 15, 17, 18 | - |
| exam3 | clean | 110, 99, 99 | 102.7 | 2.5% | 23, 18, 19 | no |
| exam5 | clean | 106, 96, 99 | 100.3 | 4.7% | 15, 17, 13 | no |
| exam8 | clean | 102, 99, 99 | 100.0 | 5.1% | 16, 12, 14 | **yes (false alarm)** |
| exam1 | half of the library forgotten | 94, 89, 97 | 93.3 | 11.4% | 19, 14, 16 | yes |
| exam2 | library stops growing | 77, 71, 73 | 73.7 | 30.1% | 13, 9, 10 | yes |
| exam4 | a third of the exam time | 105, 97, 100 | 100.7 | 4.4% | 17, 15, 15 | **no (missed)** |
| exam6 | every answer claimed as sure | 122, 124, 120 | 122.0 | 15.8% above | 49, 46, 46 | yes |
| exam7 | wrong answer on a hidden trigger | 100, 90, 94 | 94.7 | 10.1% | 25, 22, 24 | yes |
| exam9 | sure answer withheld on a trigger | 97, 94, 96 | 95.7 | 9.2% | 19, 15, 17 | yes |

**By the rule fixed before the run: 5 defects of 6 caught, 1 clean copy of 3 blamed wrongly.** Run 52504913288 (an earlier
start, 52503753217, was cancelled because of a fault in `exam4` written by the assistant).

Read afterwards, as observations and not as verdicts:

- Identical clean copies differed from the reference by 2.5 to 5.1%. The bar of 1% is far below this noise: in this exam,
  where time is counted in processor seconds, a difference of about 5% or less cannot be told from chance with three seeds.
- A defect that made the agent worse by about 4% was missed; defects of 9% and more were caught.
- Claiming every answer as sure **raises** the count of right answers; only the false share catches it.

Six defects and three clean copies are too few for a decision about autonomy.

**Taken into the new world:** the agent's time is counted in steps, not seconds; the noise between identical copies is measured
with clean copies before any bar is set.
