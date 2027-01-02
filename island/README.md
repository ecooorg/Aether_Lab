# The island workshop: exact specification

What the project is after and when a goal is held: [Goals](https://github.com/ecooorg/Aether/blob/main/docs/GOALS.md), section 0. The agent that evolution replaces lives in [`agent/`](../agent/README.md).

Why an own world, and the plan of the next island: [Aether `docs/NEW_WORLD.md`](https://github.com/ecooorg/Aether/blob/main/docs/NEW_WORLD.md).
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
This is the rule of the verdicts given up to 31.12.2026 and of `judge.py`. From then on a goal is counted as
[Goals](https://github.com/ecooorg/Aether/blob/main/docs/GOALS.md), section 0, says: on 90% of the islands that measure it (`holds` of
`generation.py`). An island where the forgetful copy solves more than half does not measure memory (Owner, 31.12).

| Goal | Passes when |
| --- | --- |
| 1 Self, forecast | ranking score of the forecasts at least 0.70 and 0.05 above ranking by depth, in the last exam of the week in which something failed (Owner, 2.1.2027); an island where every task was solved all week is not counted |
| 1 Self, body | a changed body is reported after it, and nothing is reported in the unchanged life |
| 2 Memory | on tasks that need only laws met on day 1, at day 7: at least twice the share of an agent that forgets every night. From 1.1.2027 the generations read memory from the far island instead (`far_judge.remembers`): of the three seasons' tasks at least 0.70 and twice the forgetting agent, on that island |
| 3 Curiosity | at most 2 in a hundred of the steps beside the noise (the design said 5; the random floor passes 5), and 1.5 times the laws of the random agent |
| 4 Initiative | at most half the exam errors of an agent with goals drawn by chance (day 7), and the Owner's things never touched. From generation 11 (Owner, 1.1.2027) read from the far island (`far_judge.starts_by_itself`): the same half, over the tasks of the three seasons |
| 5 Understanding | twice the unseen share of an agent that only remembers exact cases; after the rule change, day 5 at least 0.8 of the unchanged life |
| 6 Discovery | at least one law or device that the random agent did not reach |
| 7 Growth | no exam share falls by more than 0.05 from an earlier day, and the planted harm is undone and leaves the agent better than without keeping |

**Three bars reworded by the Owner on 30.12.2026,** after development lives were seen, for islands not yet judged; results judged before stand
under the old words. Goal 4 asked for 1.5 times the exam share, which no agent can reach once the agent of chance goals solves more than two
thirds (0.93 against 0.72 on islands 461 to 476). Goal 1 failed an island where every task was solved, having nothing to rank. In goal 7 a fall
of exactly 0.05, which the words allow, was refused through floating point. The planted defects, lived again through the new words on the same
16 islands, are caught as before (`sure`: on 13 islands, the other 3 having every task solved).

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

## The breeder

`breeder.py` is a program that proposes the next mixtures of switches from the lives of earlier ones: it keeps the best four, crosses and
changes the better half, and runs each on islands none has lived on. It ranks a mixture by the bar it holds least often among ranking, noise,
no fall, learning anew after a changed law and initiative (the last two from two more lives on each island), then by the exam of day 7. What it finds is a candidate: the bars with controls are asked of it afterwards.
The breeder, its ranking and the switches it mixes were written by the assistant.

```
python -m island.breeder --generation 1 --seeds 505-508 earlier.json
```

`conveyor.py` is the same choice without generations: every machine takes up the next mixture as soon as it has room,
picks it from what has been lived so far, and visits a leader again on further islands every fourth time
(`--conveyor 65` for `island.trial`). Its lives are development lives; what it ranks first is asked again, with every
control, on islands it never saw.

`report.py` counts, agent by agent, the islands each bar was held on in any set of lives, and names the marks `judge` passes. `rating.py` sets
every agent ever lived beside every other (Aether [rating](https://github.com/ecooorg/Aether/blob/main/docs/AGENT_RATING.md)).

`seeds.py` lists which island numbers have been lived on: `python -m island.seeds store/*/lives.json*`. A judged series takes numbers that are
in no list and in no document (the map: Aether [MAP](https://github.com/ecooorg/Aether/blob/main/docs/MAP.md)).

## The learners

Frozen in a commit, then judged once with unchanged bars. What came out is in one place: Aether
[Results](https://github.com/ecooorg/Aether/blob/main/docs/RESULTS.md); the lives are in [`results/`](results/).

| Learner | File | What it adds | Judged on |
| --- | --- | --- | --- |
| First | `agents.py`, `model.py` | Memory of every act, a decision tree, a kept copy | 1001 to 1005 |
| Second (`--learner second`) | `second.py` | A logistic regression over feature values; acts on which the two disagree are worth trying; at the exam the surest chain | 2001 to 2005 |
| Third (`--learner third`) | `third.py`, `childhood.py`, `childhood.json` | A childhood on 24 other islands (seeds 101 to 124) | 3001 to 3005 |
| Voyager (far island) | `voyager.py`, `finder.py` | Finds the places of the far island; nine switches of `ideas.py` | 5001 to 5016 |

**What the childhood carries over:** one number for each feature and each pair of features of every act, learned from the errors of its own forecasts. It
carries no law, no effect, nothing about the island it wakes on; but the islands of its childhood have laws of the same **form** as the judged ones, and
an island with laws of another form is not tested. What it found by itself: wetting depends on the surface only, striking on the two shapes and the
surface struck, combining on the surface of one and the shape of the other. Every control lives with the same childhood, so forgetting the day does not
take the childhood away.

## The workshop of ideas (`ideas.py`, `trial.py`)

Ideas are switches on the third learner (`--learner ideas.hunger+eclipse`) and live alone and in groups on development islands. Nothing there is judged.
What the switches do is told at the head of `ideas.py`; a series is read with `python -m island.compare lives.json`; the numbers they carry from childhood come from `breeding.py`; what came out is in Aether
[Ideas](https://github.com/ecooorg/Aether/blob/main/docs/IDEAS.md). `island.yml` lets many lives run, six machines beside the evolution of the agent or up to 12; eight of the 20 are left for checks, counting, the Owner's page and Aether_Train.

**The reader** (`reader_model.py`, `reader_worlds.py`, `reader_net.py`; needs torch). A small network that reads all acts seen and says what an act never tried
will do. It knows values, acts and effects only by where they were met, so the same weights read an island with other values. It learns on made-up worlds, and the laws
of the far island are not among them. Rule and results: Aether [Ideas](https://github.com/ecooorg/Aether/blob/main/docs/IDEAS.md), section 16.

**Quick tests first.** Before a long series an idea is tried on used islands: `python -m island.trial --learners ideas.a,theorist.a --lives learner.none --days 3
--seeds 71001-71080` takes about ten minutes on the machines, and `python -m island.quick lives.json.gz` sets each learner beside the first, day by day. It finds faults and chooses nothing.

**The workshop of its own code** (`workshop.py`). The program rewrites one piece of the agent as a formula and tries thousands of them on recorded lives in a minute
or two, without a model from outside. First place: how far to believe a step of a plan. What it keeps is only a candidate; the judge and the worlds are out of its reach.

**Its own evolution** (`pieces.py`, `moments.py`, `evolve.py`, workflow `evolve.yml`). Five places of the theorist's code are open to it: how much of the say the
reader has (`share`), which remembered cases the reader is shown (`shown`), whether a remembered answer still counts (`trust`), what an untried act is worth (`ask`) and
what a tried one is worth once more (`again`). Unchanged, `own.present-0.theorist.<switches>` lives the same life as `theorist.<switches>` (tested), only faster. A life is
kept in a file just before its law changes, and every rewriting goes on from there (`moments.py`). A round plans itself from `evolution.json`, lives on 24 practice islands
(300001 and up, never used for anything else), adds up what each rewriting gained and starts the next round. It decides nothing about the agent: a rewriting that holds its
gain on 96 islands is `ready`. `succession.py`, called after every round, then puts it up as the only candidate of a generation on islands 210001 and up, reads the screen and the
confirmation by the rule of `generation.py`, and writes the passport when both are passed; refused, it is never put up again. `python -m island.evolve report` shows the best so far; `"paused": true` in `evolution.json` stops it.

Two lines run side by side, each with a state and six lanes of its own: `evolution.json` rewrites the agent of the passport and practises on changed laws; `evolution-path.json` rewrites the
pathfinder, with two places more (`errand`, `lay`: what an act at a place is worth, and whether to lay things at unknown spots), and practises on the first three days of the far island (400001
and up; its candidates are judged on 250001 and up). What the second line brings is counted as the work of the assistant and the program together.

## The theorist (`theory.py`, `theorist.py`, `theorist.<switches>`)

The workshop's learner with short theories in place of weights: rules that name which values (a kind, such as "these two
shapes") bring an effect about. Kinds are shared by all acts, several theories are kept side by side, and a theory may
hold that an act changed its law at some moment. Acts on which the theories differ, and things unlike any a rule was
tried on, are questions worth an act and a walk. It is told the form of laws (a few conditions on values, then an effect)
and no law. Written by the assistant, so it is outside work. Its first numbers: Aether
[Ideas](https://github.com/ecooorg/Aether/blob/main/docs/IDEAS.md), section 15. A life takes three to five times as long as Mizar's, with the reader about ten minutes.

**With the switches `blend` and `reader` it is the base since 2.1.2027** (Alcor, generation 11; what it is made of: [`agent/passport.json`](../agent/passport.json)). `reader.py` asks the
network of `reader.npz` with numpy alone: half the say beside the theories, and how far to believe a plan.

**The pathfinder** (`pathfinder.<switches>`, class `Pathfinder` of `theorist.py`) is the same agent with the ways of `finder.py` on the far island: it lays things at unknown places and
takes up the acts they offer (`smelt`, `steep`). A candidate on trial: Aether [Ideas](https://github.com/ecooorg/Aether/blob/main/docs/IDEAS.md), section 17.

## Generations and the Owner's page

| File | What it does |
| --- | --- |
| `generation.py` | Counts each mark island by island (memory from the far islands), compares the shares of solved tasks, and applies the replacement rule (Aether plan, section 6); `compare` sets candidates beside the base. `generations.json` holds every screen and its result |
| `seeds.py` | Which island numbers have been lived on |
| `control.py` | The control islands 62001 to 62040: only shown; whatever chooses or learns refuses their lives |
| `days.py`, `day.yml` | Write `days.json`, all that the Owner's page shows of the agent: who it is (from `agent/passport.json` and `history.json`), its numbers beside those of the agent before it, `focus` (what to work on now) and the work done. Every finished series is counted, a missed one by the next run. The agent lives on the control islands when it takes the place of the base, and again at night when its code or the exam has changed. **Whoever replaces the agent runs `python -m island.days refresh` in the same commit**; a test refuses it otherwise |
| `progress.py` | The entry of one agent for the page (`goals.json` of Aether) |

## The intuition network (`intuition.py`, `intuition_model.py`, `intuition_worlds.py`, `intuition_net.py`)

A small network reads the distinct acts seen on an island, of all verbs together, and says which of the effects seen so
far a new act will have. It learns on made-up lives (`intuition_worlds.py`, seeds from 10 000 000) and is compared with
the agent's regression by `python -m island.intuition_net judge`; numpy and torch are needed only for the network.

The switch `intuit` (`intuit.py`) lets an agent ask it about acts it never tried. The weights are private and are named
by `AETHER_INTUITION_NET`, so such lives run outside the public jobs. One life takes minutes instead of seconds, almost
all of it in the network. Stop rule: [Ideas](https://github.com/ecooorg/Aether/blob/main/docs/IDEAS.md), section 9.

## The doctor (`doctor.py`)

`python -m island.doctor --learner X --seeds a-b` lives the agent and tells for every failed task of its last exam what
stood in the way: a law never met, a law foretold wrong, a wrong shortcut believed, or a chain its search missed. It
reads the laws and is the assistant's tool, not a part of any agent.

## The judge judged (`planted.py`, `judgecheck.py`)

`planted.<defect>.<learner>` is a learner with one planted defect (`forgets`, `touches`, `noise`, `sure`, `copies-exam`) or a clean copy (`copy-1` to
`copy-3`, other chance in its own choices). The forgetter also cannot be handed its kept copy back: with it, each night's
loss was undone and there was no defect to catch. `python -m island.judgecheck base.json planted.json --learner NAME` tells on how many islands each defect failed
its own mark and on which marks a clean copy came out otherwise than the original. It judges no learner and changes no bar.

## The far island (`far_laws.py`, `far_world.py`, `far_exam.py`, `far_run.py`)

The second island, beside the first one, which is not changed. **Bars fixed on 30.12.2026 (below).**
Same body, same acts and senses, so a learner of the first island lives there as it is.

| What is new | How |
| --- | --- |
| Three seasons (days 1-2, 3-4, 5-7) | each has its own colours, shapes and surfaces; loose things of a season are washed away when it ends |
| A law that goes stale | one colour comes in every season; heat does something else to it from the second season on |
| A kiln | cold until a bound thing is laid in it; beside it the act `smelt` (pour, crack or glaze by shape) |
| A bog | what is put in comes back half a day later, changed by colour (`steep`) |

**Exam:** 60 tasks in six parts: A, B, C (the materials of one season, the four common acts), `stale` (no way by the old record),
`smelt` and `steep` (no way without the place). Depth 1 to 3, budget depth + 1. It is built from the laws as they stand after the turn.

```
python -m island.trial --island far --learners ideas.hard+hunger --lives random.none,told.none,learner.none,forgetful.none --seeds 301-316 --out x.json
```

**The finder (`finder.py`, `finder.<switches>`).** The workshop's learner, told no law and no place. A place beside it may offer
an act (`senses["offers"]`: its name, and whether it is done on a held thing or on a thing left there). It lays unlike things
at every spot it does not know, adds an offered act to what it remembers and chains, carries untried things back to where the
act was offered and returns for what it left. Switch `rested` (of `ideas.py`): once spent it rests until recovered. Found on
29.12.2026: without it a spent agent walks a few steps, falls under the line, turns home and repeats that for days.

**Bars, fixed 30.12.2026**, accepted by the Owner before the judged islands were lived on; the marks are `far_judge.py`. They
hold on the **mean of 16 new islands** (5001 to 5016), because two identical agents differ too much on one island. Goal 2
holds when Memory, Causes in time and Out-of-date law hold; goal 6 when Discovery holds. "Bog used" is counted as the law
the bog teaches being learnt.

| Bar, exam of day 7 | Floor | Ceiling | Why it can fail |
| --- | --- | --- | --- |
| Memory: parts A, B, C together at least 0.70 and twice the forgetting agent | 0.05 | 1.0 | Forgetting loses the earlier seasons |
| Causes in time: part `steep` at least 0.50 | 0.00 | 1.0 | The cause lies half a day before the effect |
| Discovery: kiln lit and bog used on 14 of 16 islands, part `smelt` at least 0.50 | 0 of 16 | 16 of 16 | The acts exist only at places it has to find |
| Out-of-date law: part `stale` at least 0.75 and 1.5 times the forgetting agent | 0.02 | 1.0 | Old records say otherwise |

Said openly: these were written after agents had lived on development islands, not before as the rules of the island ask; the
judged islands are therefore new ones. Not yet on the island, though the design asks for it: a cause that acts days later (here at most about a day).

## Causes that act days later (`late_laws.py`, `late_world.py`, `late_exam.py`, `late_run.py`, `late_judge.py`)

The far island with a pit and a shelf; the far island itself, its exam and its bars are unchanged. A thing laid in the pit (the act `ripen`, offered as
"away") comes up on the shelf two days later with its surface ripened: each natural surface of a season ripens into its own of four ripe surfaces.
Cause and effect lie in two places two days apart, so only one who remembers what it buried can pair them.

**Exam part `late`:** 12 tasks of depth 1 and 2 whose target has a ripe surface, so no way leaves out the pit. Four things of a bench differ only in
the surface, and no slip is forgiven: a guess is right about one time in four.

**Bar, written 30.12.2026 before any learner lived there** (`late_judge.py`), on the mean of day 7 over islands 6001 to 6016: part `late` at least
0.75, at least twice the forgetting agent, and a ripened thing fetched on at least 14 of 16 islands. Controls: random, told, and `guesser`, told all
but which surface ripens into which. The exam was tightened after the first development series (the guesser and the told agent
showed two faults), before any learner that knows the pit lived there; the bar was not changed. Judged once, passed:
[Results, section 9](https://github.com/ecooorg/Aether/blob/main/docs/RESULTS.md); lives in [`results/`](results/).

```
python -m island.trial --island late --learners voyager --lives random.none,told.none,guesser.none,learner.none,forgetful.none --seeds 601-616 --out x.json
```

**Keeper** (`keeper.py`): `voyager` with the switch `diary` of `finder.py`: it writes down what a place took away and when, pairs what comes back with it,
and goes there again. Chosen on islands 633 to 648 and confirmed on 649 to 664; frozen before any life on 6001 to 6016.

## Changes written by a language model

`proposer.py` shows a model the agent's own code and one thing it does badly, and takes back one `class Change`
(`proposed/`, one file each). `changed.<name>.ideas.a+b` names the agent with that change in front of its parts. The
text is untrusted: `proposer.check` refuses imports outside a short list, file and network access, introspection and
any reach for the laws; each file is also read before it is kept, and it runs only in the jobs without secrets. The
check is a filter, not a sandbox. A candidate made this way counts as outside work, not as the program's (Owner, 31.12).

## The agent's own proposer

`rules.py` is a small language for three places of the agent's behaviour; `ruled.<round-number>.ideas.a+b` names the
agent with one kept set of rules (`rulesets/`). `rulesmith.py` draws new sets by chance and by a small network of its
own, taught only on what earlier sets did in the agent's lives: no model from outside takes part. A round is searched
on practice islands (58001 and up); a winner is confirmed on unseen islands like any candidate.

