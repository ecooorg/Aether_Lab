"""C2 The larger team: the first three of `team` and the three of the second queue that joined by its rules.

`library`, `descent` and `lists` stayed in and each found rows `team` had not. They work on one memory with the others;
what `lists` finds with its two extra letters stays with it, since the other members cannot take such programs apart.
In an exam every member gets time by what it lately brought for its time, not an equal part as in `team`.
Without: the same members, the same turns and the same time, but each learns only from its own finds.
"""

from __future__ import annotations

from . import descent, library, lists, team


def plain(program: str) -> bool:
    """Written without the letters for lists."""
    return "O" not in program and "P" not in program


class Participant(team.Participant):
    MEMBERS = {
        **team.Participant.MEMBERS,
        "library": library.Participant,
        "descent": descent.Participant,
        "lists": lists.Participant,
    }

    def prepare(self, name, made):
        made.memory = self.memory  # `library` keeps its table in a file of its own
        if name == "lists" and not self.without:
            made.right = {**made.stored.get("right", {}), **self.right}

    def exchange(self, member):
        lister = self.members.get("lists")
        if self.without or lister is None:
            return
        if member is lister:
            for program, count in lister.right.items():
                if plain(program) and program not in self.right:
                    self.right[program] = count
                    self.fresh.append(program)
        else:
            for program in self.right.keys() - lister.right.keys():
                lister.right[program] = self.right[program]

    def passed_on(self, programs):
        return [p for p in programs if plain(p)]

    def share_of_exam(self):
        rate = self.stored.get("rate", {})
        most = max([*rate.values(), 1e-9])
        return {name: max(0.15, rate.get(name, most) / most) for name in self.members}

    def keep(self):
        made = super().keep()
        lister = self.members.get("lists")
        if lister is not None and not self.without:
            made["members"]["lists"] = {"right": {p: n for p, n in lister.right.items() if not plain(p)}}
        made["rate"] = {name: self.gain[name][0] / self.gain[name][1] for name in self.members}
        return made

    def save(self, folder):
        super().save(folder)
        member = self.members.get("library")
        if member is not None and not member.without:
            member.write_library(folder)
