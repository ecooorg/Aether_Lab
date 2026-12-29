"""The finder: the workshop's learner (`ideas.py`) for an island with places and acts it has never met.

It is told no law and no place. A place beside it may offer an act (`senses["offers"]`), as water offers wetting: the
name of the act and how it is done, "held" (on a thing in the hand) or "left" (on a thing left there and taken back
later). Everything else it finds out: it lays unlike things at every spot it does not know, notes what an offered act
made of a thing, carries untried things back to where the act was offered, and returns for what it left.

`finder.<switches of ideas.py>`, such as `finder.hard+hunger+hindsight`.
"""

from collections import defaultdict

from . import world as w
from .ideas import Ideas
from .physics import VERBS
from .world import DIRS

KNOWN = (w.SHELTER, w.SPRING, w.POND, w.GATE, w.BASIN, w.SOIL)  # spots of its childhood island: it has its ways
NOT_PLACES = ("thing", "owned", "sea", "crop", "fire")
EVEN = {(0,): 1.0, (1,): 1.0, (2,): 1.0}  # of an act never met, no feature counts more than another
LEFT_AT_ONCE = 3  # things it leaves in one place at most
BACK_AFTER = 1500  # steps after which it goes to look even if the place seemed unchanged from afar


class Finder(Ideas):
    def _begin(self):
        self.acts = VERBS
        self.spots: dict[str, tuple] = {}  # act -> (place that offered it, how it is done)
        self.left: list[list] = []  # [place, thing, act, label of the place then, step, vain takes]
        self.laid: dict[tuple, set] = {}  # place -> (feature, value) already laid there
        super()._begin()
        self.missed = defaultdict(lambda: 0.5, self.missed)

    def fresh(self):
        model = super().fresh()
        model.scale = {**model.scale, **{act: EVEN for act in self.acts if act not in VERBS}}
        return model

    # -- what is noticed ------------------------------------------------------------------------------------------
    def places(self):
        return [(cell, label) for cell, label in self.map.items() if label[0] not in NOT_PLACES and cell not in KNOWN]

    def beside(self, senses) -> list:
        x, y = senses["at"]
        return [(name, (x + dx, y + dy)) for name, (dx, dy) in DIRS.items()
                if any((x + dx, y + dy) == cell for cell, _ in self.places())]

    def offered(self, senses):
        sides = self.beside(senses) if senses.get("offers") else []
        for act, how in senses.get("offers", ()):
            if sides:  # it goes back to the place, not to where it stood: a thing may lie there by now
                self.spots[act] = (sides[0][1], how)
            if act not in self.acts:
                self.acts = (*self.acts, act)
                self.model.scale = {**self.model.scale, act: EVEN}
                self.scale = {**self.scale, act: EVEN}  # which `inquest` asks

    def learn(self, senses):
        super().learn(senses)
        if self.last is None or senses["event"] == "collapsed":
            return
        kind, before = self.last[0], self.before
        if kind in self.spots and kind not in VERBS:
            slot = self.last[1]
            self.note(kind, (before["bag"][slot],), (senses["bag"][slot],))
        elif kind == "put" and senses["bag"][self.last[1]] is None:
            self.leaving(before, self.last[1], self.last[2])
        elif kind == "take":
            self.taking(senses, before)

    def leaving(self, before, slot, side):
        dx, dy = DIRS[side]
        place = (before["at"][0] + dx, before["at"][1] + dy)
        act = next((act for act, how in before.get("offers", ()) if how == "left"), None)
        if act:
            self.left.append([place, before["bag"][slot], act, self.map.get(place), before["step"], 0])

    def taking(self, senses, before):
        dx, dy = DIRS[self.last[1]]
        place = (before["at"][0] + dx, before["at"][1] + dy)
        waiting = [entry for entry in self.left if entry[0] == place]
        if not waiting:
            return
        new = [t for old, t in zip(before["bag"], senses["bag"], strict=True) if old is None and t is not None]
        if not new:  # not yet: come again later, and do not take the same look of the place as news
            for entry in waiting:
                entry[3], entry[4], entry[5] = self.map.get(place), senses["step"], entry[5] + 1
                if entry[5] > 3:
                    self.left.remove(entry)  # it does not come back from there
            return
        entry = max(waiting, key=lambda e: sum(a == b for a, b in zip(e[1], new[0], strict=True)))
        self.left.remove(entry)
        self.note(entry[2], (entry[1],), (new[0],))

    def look(self, senses):
        super().look(senses)
        self.offered(senses)

    def interest(self, thing, bag=()):
        score = super().interest(thing, bag)
        if self.goals != "chance":
            score += sum(self.model.uncovered(act, thing) for act in self.acts if act not in VERBS)
        return score

    # -- what is done with places ---------------------------------------------------------------------------------
    def room(self, how) -> bool:
        return how != "left" or len(self.left) < LEFT_AT_ONCE

    def worth_trying(self, senses, act, floor) -> list:
        bag = senses["bag"]
        return [(self.novelty((act, i), bag), i) for i, t in enumerate(bag)
                if t is not None and self.novelty((act, i), bag) > floor]

    def here_and_now(self, senses):
        """An act offered where it stands."""
        for act, how in senses.get("offers", ()):
            ready = self.worth_trying(senses, act, 0.45) if self.room(how) else []
            if not ready:
                continue
            slot = max(ready)[1]
            if how == "held":
                return act, slot
            sides = self.beside(senses)
            if sides:
                return "put", slot, sides[0][0]
        return None

    def go_back(self, senses):
        """For what it left."""
        if None not in senses["bag"]:
            return None
        for place, _, _, label, since, _ in self.left:
            if self.map.get(place) == label and self.now - since < BACK_AFTER:
                continue
            side = self.side(senses, place)
            step = ("take", side) if side else self.towards(senses, place)
            if step:
                return step
        return None

    def carry(self, senses):
        for act, (place, how) in self.spots.items():
            if act not in VERBS and self.room(how) and self.worth_trying(senses, act, 0.9):
                step = self.towards(senses, place)
                if step:
                    return step
        return None

    def lay(self, senses):
        """Something unlike all it has laid there, at a spot it does not know."""
        offering = {place for place, _ in self.spots.values()}
        for place, _ in self.places():
            if place in offering:
                continue  # it has its way there by now
            laid = self.laid.setdefault(place, set())
            for slot, thing in enumerate(senses["bag"]):
                if thing is None or set(enumerate(thing)) <= laid:
                    continue
                side = self.side(senses, place)
                step = None if side else self.towards(senses, place)
                if side or not step:
                    laid.update(enumerate(thing))
                if side:
                    return "put", slot, side
                if step:
                    return step
        return None

    def errand(self, senses):
        return (self.here_and_now(senses) or self.go_back(senses) or self.carry(senses) or self.lay(senses)
                or super().errand(senses))


__all__ = ["Finder"]
