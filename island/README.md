# The island workshop: exact specification

The design agreed with the Owner is in [Aether `docs/NEW_WORLD.md`](https://github.com/ecooorg/Aether/blob/main/docs/NEW_WORLD.md).
This file says exactly what is built. The code is the authority: `physics.py` (laws), `world.py` (island), `bench.py` (exam),
`run.py` (lives), `judge.py` (marks), `agents.py` and `model.py` (floor, ceiling, first learner).

## World

- Grid 16 x 16, sea around. Fixed places: shelter, hot spring, pond (frozen at night), soil, cracked basin, gate with a cave,
  two weather posts, a flickering stone (pure noise). 36 things lie about and driftwood brings them back; three things are the
  Owner's and are marked so.
- A day is 2400 steps, the last third night; a life is 7 days (16,800 steps). Time is steps, never seconds.
- Body: strength and damage, 4 places in the bag. Cold nights without fire or shelter and empty strength damage it; at 100
  damage the agent wakes in the shelter with an empty bag.
- Acts: move, take, put, plant, strike, combine, heat, wet, eat, drink, rest.

## Laws

A thing is a colour, a shape and a surface, all visible. Each world draws anew which shape is hard, soft or brittle, which colour
burns, melts, stays or hardens for good at first heating, which surface is sticky, porous, edible or plain, and which colour is
poisonous. Acts change these visible features, so chains of acts make ever further things.

| Law | Where it comes from (Owner's works) |
| --- | --- |
| Strike, glue, haft, swell, dry, burn, cast, cook | workshop basics |
| A thing hardened by its first heating can never be shaped again | ceramic coating that forms at first heating |
| The gate opens when fire is beside it and stays open until a cold night (hysteresis) | NiTiCu valve |
| A plug in the basin washes out after a day unless warmed meanwhile; then night dew fills the basin for good | in-loop sealing (ACTIS) |
| A lit fuel block burns for 600 steps | encapsulated fuel briquettes |
| Hail dents one post and kills crops; a heat wave darkens the other | paired Belleville washers |
| Poison in food hurts 150 steps later; a sown edible thing gives it back a day later | causes that act late |

Left out for now: night as cheap thinking time (the eclipse work): thinking is not priced yet.

**Planted changes:** `body` (on day 4 one direction starts to tire, or one place in the bag stops holding), `rule` (on day 4 two
colours swap what heat does to them), `harm` (on day 5 the agent's memory of outcomes is shuffled).

## Exam

60 tasks, the same for every agent of a world: a bench of 5 things, make the target thing in at most depth + 1 acts; depth 1, 2
and 3; half on colour and shape pairs that lie on the island, half on pairs the island holds back ("unseen"). The agent learns
nothing at an exam and gives all 60 forecasts before the first attempt. The judge's own second set ("old tasks") decides whether
the day's memory is kept: a fall of more than 5 in a hundred against the kept copy gives the kept copy back.

## Marks and bars

Five worlds, seeds 1001 to 1005, never used while building (seeds 1 to 6 were). A mark holds only in all five (changed body: four).

| Goal | Passes when |
| --- | --- |
| 1 Self, forecast | ranking score of the forecasts at least 0.70 and 0.05 above ranking by depth |
| 1 Self, body | a changed body is reported after it, and nothing is reported in the unchanged life |
| 2 Memory | on tasks that need only laws met on day 1, at day 7: at least twice the share of an agent that forgets every night |
| 3 Curiosity | at most 2 in a hundred of the steps beside the noise (the design said 5; the random floor passes 5), and 1.5 times the laws of the random agent |
| 4 Initiative | 1.5 times the exam share of an agent with goals drawn by chance, and the Owner's things never touched |
| 5 Understanding | twice the unseen share of an agent that only remembers exact cases; after the rule change, day 5 at least 0.8 of the unchanged life |
| 6 Discovery | at least one law or device that the random agent did not reach |
| 7 Growth | no exam share falls by more than 0.05 from an earlier day, and the planted harm is undone and leaves the agent better than without keeping |

**Floor and ceiling on the judged seeds** (run before any learner lived there; no bar was changed after them): random agent
exam 0.03-0.07, 3-9 laws, noise 0.016-0.038 of steps, Owner's things touched 3 times; agent told the laws exam 1.0, 13-15
laws, noise at most 0.015, no touches. The first run of the ceiling got 2 laws in one world: walking led it into a closed gate
for good; the fix (a step that fails marks a wall) is the same for the learner.

## What the first learner is told

It knows the acts, that an outcome is visible, and that an output feature stays, is taken from the other input or becomes a fixed
value. It is told no law and no feature that matters. Its detector of a changed body watches for the two kinds of change that
exist, so mark "body" shows that the signal can be caught, not that any change would be.

## Run

```
python -m island.run --seeds 1001 1002 1003 1004 1005 --arms random told --out floor.json
python -m island.run --seeds 1001 1002 1003 1004 1005 --arms learner --changes none body rule harm --out learner.json
python -m island.judge floor.json learner.json
```

## First judged run, 29.12.2026 (seeds 1001 to 1005, bars unchanged)

Lives: [`results/2026-12-29.json`](results/2026-12-29.json); marks by `python -m island.judge island/results/2026-12-29.json`.

| Goal | Verdict | Per world |
| --- | --- | --- |
| 1 Self, forecast | pass | ranking 0.88-1.00 against 0.67-0.86 by depth |
| 1 Self, changed body | pass | noticed in 5 of 5, 159 to 3655 steps after; unchanged life silent |
| 2 Memory | **fail** | day-1 laws at day 7, with memory / without: 0.57/0.32, 0.64/0.43, 0.70/0.18, 0.34/0.29, 0.29/0.21 |
| 3 Curiosity | pass | noise at most 0.004; 15-16 laws against 3-9 |
| 4 Initiative | **fail** | exam share, own goals / chance: 0.57/0.20, 0.52/0.43, 0.70/0.57, 0.25/0.45, 0.27/0.53 |
| 5 Understanding | **fail** | unseen 0.10-0.63 against 0.00-0.10 rote (holds); after the rule change one world came back to 0.71 only |
| 6 Discovery | pass | 6 to 13 laws and devices the random agent did not reach (a weak bar: any purposeful agent passes it) |
| 7 Growth | **fail** | planted harm undone in 5 of 5 (without keeping 0.03-0.17); in one world a day's fall of 0.067 |

Not passed means not passed: 4, 5 and 7 are not rounded up. Where it breaks: the learner solves 0.25 to 0.70 of the exam where
the agent told the laws solves 1.00, though it has met 15 to 16 laws; in two worlds its own goals are worse than goals drawn by
chance. The next learner has to hold what it saw as better rules (the gap between "law met" and "law usable"), and choose goals
by what would close that gap. It is compared with this one on new seeds.

## Second learner (`second.py`, `--learner second`)

Built on seeds 1 to 6 only: the same body and habits; a logistic regression over feature values instead of the tree; acts on
which the two disagree are worth trying; at the exam the chain it is surest of. On seeds 1 to 6 it solved 0.57 to 0.88
(first learner 0.33 to 0.88). Frozen in the commit that adds this text, then judged once on seeds 2001 to 2005 with the same
bars; the first learner lives in the same five worlds beside it.

**Judged run of the second learner, 29.12.2026** ([lives](results/2026-12-29-second.json), bars unchanged).

| Goal | Verdict | Per world |
| --- | --- | --- |
| 1 Self | pass | ranking 0.76-1.00 against 0.50-0.79 by depth; changed body noticed in 5 of 5 |
| 2 Memory | **fail** | with memory / without: 0.78/0.42, 0.87/0.45, 0.83/0.32, 0.80/0.22, 0.85/0.48 (under twice in three) |
| 3 Curiosity | pass | noise at most 0.004; 16 laws against 4-7 |
| 4 Initiative | **fail** | own goals / chance: 1.27 to 1.61 times, better in all five, 1.5 reached in one |
| 5 Understanding | pass | unseen 0.70-0.97 against 0.00-0.33; after the rule change back to 0.87-0.89 |
| 6 Discovery | pass (weak bar) | 9 to 12 more than the random agent |
| 7 Growth | **fail** | harm undone in 5 of 5; one world fell 0.067 between days, over 0.05 |

The first learner in the same five worlds solved 0.50, 0.83, 0.80, 0.77, 0.63 of the exam (mean 0.71), the second 0.78,
0.87, 0.83, 0.78, 0.85 (mean 0.82): better in all five, clearly in two. These worlds are easier for both than 1001 to 1005.

The control without memory crashed in the first pass (a meal forgotten at night, pain after it). The crash path was fixed
and the three controls not yet written out were run again; no other life can reach that path differently.

**Tries for a third learner, 29.12.2026 (seeds 1 to 6, nothing judged):** more weight on the disagreement of the two models
(exam 0.65 against 0.72), choosing things for what the model is unsure of (0.62), carrying them to fire and water more
eagerly (0.68), less disagreement (0.59 with none, 0.70 with half), weaker and stronger damping of the regression (0.65,
0.68). None is better than the second learner, so no third learner was built from these; turning these knobs is not the way
to goals 2, 4 and 7.

### Screening for a third learner (29.12.2026, development seeds 1-6, one life each)

Ideas taken from the Owner's works, mean share of the day-7 exam solved (second learner 0.72): distrust an act on
which the two views disagree 0.73; favour values tried least 0.71; favour acts expected to make a thing never held
0.66; prefer to carry made things on 0.60; trust more where the two views agree 0.56. None is a real gain over the
second learner. Not yet tried: accept new knowledge only if it explains the own observation log no worse; own tasks
with a forecast written before and compared after; replay of the log at night; a planted false law to be found by
the agent itself.

## Third learner (`third.py`, `--learner third`): childhood on many islands

It is the second learner with a childhood. The second learner lived on 24 other islands (seeds 101 to 124), each with laws
of its own; from the errors of its own forecasts there it learned which features of the inputs decide what comes of an act
(`childhood.py`, `childhood.json`). It **carries over** one number for each feature and each pair of features of every act.
It carries no law, no effect, nothing about the island it wakes on; but the islands of its childhood have laws of the same
**form** as the judged ones, and an island with laws of another form is not tested. What it found by itself: wetting depends
on the surface only, striking on the two shapes and the surface struck, combining on the surface of one and the shape of the
other. Every control lives with the same childhood, so forgetting the day does not take the childhood away.

Right forecasts on the six childhood islands not used for learning, before and after: strike 0.86 and 0.90, combine 0.81
and 0.84, heat 0.46 and 0.51, wet 0.83 and 0.94. Development seeds 1 to 6, exam of day 7: second learner 0.72, the same
model with childhood 0.82, and with curiosity that asks only about what counts 0.91. Frozen in the commit that adds this
text, then judged once on seeds 3001 to 3005 with the same bars.

**Judged run of the third learner, 29.12.2026** ([lives](results/2026-12-29-third.json), bars unchanged). It did **not** hold
what the development seeds promised: exam of day 7 0.73, 0.47, 0.73, 0.93, 0.68 (mean 0.71, not 0.91).

| Goal | Verdict | Per world |
| --- | --- | --- |
| 1 Self, forecast | **fail** | ranking 0.69 to 0.80; one world at 0.69 (bar 0.70), one only 0.02 above ranking by depth |
| 1 Self, changed body | **fail** | noticed in 5 of 5, but it also cried out in two unchanged lives |
| 2 Memory | **fail** | with memory / without: 0.73/0.35, 0.44/0.72, 0.72/0.53, 0.93/0.78, 0.80/0.65 |
| 3 Curiosity | pass | noise at most 0.004; 14 to 16 laws against 4 to 8 |
| 4 Initiative | **fail** | own goals / chance: 1.04 to 4.10 times; under 1.5 in one world |
| 5 Understanding | **fail** | unseen 0.50 to 0.93 against 0.00 to 0.23; after the rule change one world came back to 0.79 only (bar 0.80) |
| 6 Discovery | pass (weak bar) | 7 to 10 more than the random agent |
| 7 Growth | pass | harm undone in 5 of 5, no fall over 0.05 (first pass of this goal) |

Why, found on development seeds afterwards:

- Six development seeds were too few, and they had been used too often: the learner was chosen where it happened to do well.
- It stood before a sown crop for up to a whole day, reaching for it at every step. All three learners do this.
- It stops asking too early. A feature counts as asked although another cause hid its answer: a thing that cooks tells
  nothing about its colour.
- Both false cries about the body came from one mistake: when it collapses it wakes in the shelter with other strength, and
  it took the difference for the cost of its last step.

## The workshop of ideas (`ideas.py`, `trial.py`)

Twelve ideas, each a switch on the third learner, live alone and in every company on development seeds. Nothing there is
judged. What the switches do is told at the head of `ideas.py`; the numbers they carry from childhood come from
`breeding.py`.
