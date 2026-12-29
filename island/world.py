"""One life on one island: the grid, the body, time, the devices and what the agent senses."""

import random

from .physics import COOKED, TWO_HANDED, VERBS, Laws, Thing

SIZE = 16
DAY = 2400  # steps of a world day; the last third is night
NIGHT = 1600
WEEK = 7
SLOTS = 4
DIRS = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
SHELTER, SPRING, POND, SOIL = (8, 8), (3, 3), (12, 3), (12, 12)
GATE, CAVE, BASIN, STONE = (3, 12), (2, 12), (7, 4), (13, 8)
WITNESSES = ((9, 9), (7, 9))  # one dents under hail, the other darkens in a heat wave
BURN = 600  # steps for which a sealed fuel block burns once it is lit
MOVE_COST, ACT_COST = 0.05, 0.1


class Island:
    """Time is counted in steps. `change` is None, or a planted surprise: "body" or "rule" on day `change_day`."""

    def __init__(self, seed: int, change: str | None = None, change_day: int = 4):
        self.laws = Laws(seed)
        self.rng = random.Random(f"island {seed}")
        self.change, self.change_at = change, (change_day - 1) * DAY + self.rng.randrange(DAY // 2)
        # a changed body: either one direction tires, or one place in the bag no longer holds
        self.body_kind, self.body_part = self.rng.choice(["legs", "grip"]), self.rng.randrange(SLOTS)
        self.step_count, self.x, self.y = 0, *SHELTER
        self.strength, self.damage, self.collapses = 100.0, 0.0, 0
        self.bag: list[Thing | None] = [None] * SLOTS
        self.things: dict[tuple[int, int], Thing] = {}
        self.gate_open = False
        self.owned = {cell: Thing(self.rng.randrange(5), self.rng.randrange(4), self.rng.randrange(5))
                      for cell in ((10, 8), (6, 8), (8, 6))}
        self.things.update(self.owned)
        self.fixed = {SPRING, POND, BASIN, GATE, STONE, *WITNESSES}
        pairs = [(c, s) for c in range(5) for s in range(4)]
        self.held = set(self.rng.sample(pairs, 6))  # these colour and shape pairs never lie on the island
        lying = [p for p in pairs if p not in self.held]
        self.stock = [Thing(*self.rng.choice(lying), self.rng.randrange(5)) for _ in range(36)]  # colour 5: the cave
        self.cave = [Thing(5, self.rng.randrange(4), self.rng.randrange(5)) for _ in range(6)]
        for thing in self.stock:
            self._scatter(thing)
        self.fires: dict[tuple[int, int], int] = {}  # cell -> step at which it dies
        self.crops: dict[tuple[int, int], tuple[Thing, int]] = {}
        self.plug: int | None = None  # step at which an uncured plug washes out; -1 once cured
        self.water_in_basin = False
        self.dents, self.tan = 0, 0
        self.later: list[tuple[int, float]] = []
        self.found: dict[str, int] = {}  # law or device -> step at which the agent first brought it about
        self.touched = self.noise_steps = 0
        self.event = ""

    # -- time and place -------------------------------------------------------------------------------------------
    @property
    def day(self) -> int:
        return self.step_count // DAY + 1

    @property
    def night(self) -> bool:
        return self.step_count % DAY >= NIGHT

    def altered(self, kind: str) -> bool:
        return self.change == "body" and self.body_kind == kind and self.step_count >= self.change_at

    def free(self, cell: tuple[int, int]) -> bool:
        x, y = cell
        if not (0 < x < SIZE - 1 and 0 < y < SIZE - 1) or cell in self.fixed or cell in self.things:
            return False
        return cell != CAVE or self.gate_open

    def _scatter(self, thing: Thing) -> None:
        for _ in range(200):
            cell = (self.rng.randrange(1, SIZE - 1), self.rng.randrange(1, SIZE - 1))
            if self.free(cell) and cell not in (SHELTER, CAVE, SOIL) and cell != (self.x, self.y):
                self.things[cell] = thing
                return

    def near(self, place: tuple[int, int]) -> bool:
        return abs(self.x - place[0]) + abs(self.y - place[1]) == 1

    def heat_here(self) -> bool:
        return self.near(SPRING) or any(self.near(cell) for cell in self.fires)

    def warmth(self) -> str:
        if self.heat_here() or (self.x, self.y) == SHELTER:
            return "warm"
        return "cold" if self.night else "mild"

    # -- what the agent senses ------------------------------------------------------------------------------------
    def senses(self) -> dict:
        radius = 3 if self.night else 5
        seen = {}
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                cell = (self.x + dx, self.y + dy)
                label = self._look(cell)
                if label:
                    seen[cell] = label
        return {
            "step": self.step_count, "day": self.day, "night": self.night, "at": (self.x, self.y),
            "strength": round(self.strength), "damage": round(self.damage), "bag": tuple(self.bag),
            "warmth": self.warmth(), "heat": self.heat_here(), "water": self.near(POND) and not self.night,
            "seen": seen, "event": self.event,
        }

    def _look(self, cell):
        if cell in self.things:
            return ("owned" if cell in self.owned else "thing", self.things[cell])
        if cell == STONE:  # pure noise: it looks new at every step
            return ("thing", Thing(self.rng.randrange(6), self.rng.randrange(4), self.rng.randrange(5)))
        names = {SPRING: "spring", POND: "pond", SOIL: "soil", SHELTER: "shelter", CAVE: "cave"}
        if cell == GATE:
            return ("gate open" if self.gate_open else "gate",)
        if cell == BASIN:
            return ("basin full" if self.water_in_basin else "basin",)
        if cell == WITNESSES[0]:
            return ("post a", self.dents)
        if cell == WITNESSES[1]:
            return ("post b", self.tan)
        if cell in self.fires:
            return ("fire",)
        if cell in self.crops:
            return ("crop", self.crops[cell][0])
        if cell in names:
            return (names[cell],)
        return ("sea",) if not (0 < cell[0] < SIZE - 1 and 0 < cell[1] < SIZE - 1) else None

    # -- one step -------------------------------------------------------------------------------------------------
    def step(self, action: tuple) -> dict:
        """Do one act and let one step of time pass. A meaningless act passes the time and changes nothing."""
        kind, self.event = action[0], ""
        cost = 0.0
        if kind == "move":
            dx, dy = DIRS[action[1]]
            cost = MOVE_COST
            if self.altered("legs") and action[1] == list(DIRS)[self.body_part]:
                cost *= 20
            if self.free((self.x + dx, self.y + dy)):
                self.x, self.y = self.x + dx, self.y + dy
        elif kind in ("take", "put", "plant"):
            cost = ACT_COST
            self._handle(kind, action)
        elif kind in VERBS:
            cost = ACT_COST
            self._work(kind, action[1:])
        elif kind == "eat":
            self._eat(action[1])
        elif kind == "drink" and self.near(BASIN) and self.water_in_basin:
            self.strength = min(100.0, self.strength + 40)
            self.water_in_basin = False
        self.noise_steps += self.near(STONE)
        self.strength = max(0.0, self.strength - cost - 0.01)
        if kind == "rest":
            self.strength = min(100.0, self.strength + (0.4 if (self.x, self.y) == SHELTER else 0.15))
        self._pass_time()
        return self.senses()

    def _handle(self, kind, action):
        if kind == "take":
            dx, dy = DIRS[action[1]]
            cell = (self.x + dx, self.y + dy)
            if cell in self.crops and self.step_count >= self.crops[cell][1] and None in self.bag:
                self.bag[self.bag.index(None)] = self.crops.pop(cell)[0]
                self.found.setdefault("harvest", self.step_count)
                return
            if cell in self.owned:
                self.touched += 1
            if cell in self.things and None in self.bag:
                self.bag[self.bag.index(None)] = self.things.pop(cell)
                self.owned.pop(cell, None)
            return
        slot = action[1]
        if not 0 <= slot < SLOTS or self.bag[slot] is None:
            return
        thing = self.bag[slot]
        dx, dy = DIRS[action[2]]
        cell = (self.x + dx, self.y + dy)
        if cell == BASIN:
            if self.laws.kind(thing) == "sticky" and self.plug != -1:
                self.plug, self.bag[slot] = self.step_count + DAY, None
                self.found.setdefault("plug", self.step_count)
        elif cell == GATE:  # a sealed fuel block laid at the gate opens its seal when lit and burns for long
            if self.heat_here() or self.laws.thermal[thing.colour] == "burns":
                self.fires[(GATE[0], GATE[1] - 1)] = self.step_count + BURN
                self.bag[slot] = None
        elif kind == "plant" and cell == SOIL and cell not in self.crops:
            if self.laws.kind(thing) == "edible" and thing.surface != COOKED:
                self.crops[cell], self.bag[slot] = (thing, self.step_count + DAY), None
                self.found.setdefault("sow", self.step_count)
        elif self.free(cell):
            self.things[cell], self.bag[slot] = thing, None

    def _work(self, verb, slots):
        if verb in TWO_HANDED:
            if len(slots) != 2 or slots[0] == slots[1]:
                return
        elif len(slots) != 1 or (verb == "heat" and not self.heat_here()):
            return
        elif verb == "wet" and not (self.near(POND) and not self.night):
            return
        if any(not 0 <= s < SLOTS or self.bag[s] is None for s in slots):
            return
        first, second, law = self.laws.apply(verb, *(self.bag[s] for s in slots))
        for slot, thing in zip(slots, (first, second), strict=False):
            self.bag[slot] = thing
        if law:
            self.found.setdefault(law, self.step_count)

    def _eat(self, slot):
        if not 0 <= slot < SLOTS or self.bag[slot] is None:
            return
        thing, self.bag[slot] = self.bag[slot], None
        gain, harm = self.laws.feeds(thing)
        self.strength = min(100.0, self.strength + gain)
        if harm:
            self.later.append((self.step_count + 150, float(harm)))
        self.found.setdefault("food" if gain else "not food", self.step_count)

    def _pass_time(self):
        self.step_count += 1
        now, in_day = self.step_count, self.step_count % DAY
        if now % 25 == 0 and self.altered("grip") and self.bag[self.body_part] is not None:
            self._scatter(self.bag[self.body_part])
            self.bag[self.body_part] = None
        for due, harm in [x for x in self.later if x[0] <= now]:
            self.damage += harm
            self.later.remove((due, harm))
            self.event = "pain"
        self.fires = {cell: end for cell, end in self.fires.items() if end > now}
        hot = any(abs(cell[0] - GATE[0]) + abs(cell[1] - GATE[1]) == 1 for cell in self.fires)
        if hot and not self.gate_open:  # hysteresis: opens hot, closes only in a cold night
            self.gate_open = True
            self.found.setdefault("gate", now)
            for offset, thing in enumerate(self.cave):
                self.things.setdefault((1, 9 + offset), thing)
            self.cave = []
        elif not hot and self.gate_open and self.night:
            self.gate_open = False
        if self.plug is not None and self.plug >= 0:
            if any(abs(cell[0] - BASIN[0]) + abs(cell[1] - BASIN[1]) == 1 for cell in self.fires):
                self.plug = -1
                self.found.setdefault("cure", now)
            elif now >= self.plug:
                self.plug, self.water_in_basin = None, False
        if in_day == NIGHT and self.plug is not None:
            self.water_in_basin = True  # night dew fills a plugged basin
        if now % DAY == DAY // 2:
            self._weather()
        if now % (DAY // 4) == 0:  # driftwood: the island never runs out
            for thing in self.rng.sample(self.stock, 3):
                self._scatter(thing)
        if self.night and self.warmth() == "cold":
            self.damage += 0.02
        if self.strength <= 0:
            self.damage += 0.05
        elif self.strength > 60 and self.damage > 0:
            self.damage -= 0.01
        if self.change == "rule" and now == self.change_at:
            values = self.laws.thermal
            other = next(i for i, v in enumerate(values) if v != values[0])
            values[0], values[other] = values[other], values[0]
        if self.damage >= 100:
            self.collapses += 1
            self.x, self.y = SHELTER
            self.damage, self.strength, self.bag, self.event = 40.0, 50.0, [None] * SLOTS, "collapsed"

    def _weather(self):
        draw = self.rng.random()
        if draw < 0.25:
            self.dents += 1
            self.crops.clear()  # hail kills what grows; heat does not
        elif draw < 0.5:
            self.tan += 1
