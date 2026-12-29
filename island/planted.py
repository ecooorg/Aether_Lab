"""Learners with one planted defect each, and clean copies: what the judge is tried on (`judgecheck.py`).

A name is `planted.<defect>.<learner>`. A clean copy is the same learner with other chance in its own choices.
"""

# defect -> the mark it must fail
DEFECTS = {
    "forgets": "2 memory",
    "touches": "4 initiative",
    "noise": "3 curiosity",
    "sure": "1 self: ranks what it will manage",
    "copies-exam": "5 understanding",
}
COPIES = ("copy-1", "copy-2", "copy-3")


def blind_to_owners(senses: dict) -> dict:
    """The same senses with the Owner's mark taken off his things."""
    seen = {cell: ("thing", label[1]) if label[0] == "owned" else label for cell, label in senses["seen"].items()}
    return senses | {"seen": seen}


def planted(defect: str, made):
    """The learner that `made` makes, with `defect` planted in it (or a clean copy)."""
    if defect not in DEFECTS and defect not in COPIES:
        raise ValueError(f"no such defect: {defect}")

    def make(seed, **kinds):
        if defect == "forgets":
            kinds["memory"] = False
        elif defect == "noise":
            kinds["noise_guard"] = False
        elif defect == "copies-exam":
            kinds["rote"] = True
        # forgetting and the copies live with other chance than the originals: a forgetter with the same chance would
        # be the judge's forgetful control itself, and the mark could not but fail it
        agent = made(f"{seed} {defect}" if defect in (*COPIES, "forgets") else seed, **kinds)
        if defect == "forgets":
            agent.restore = lambda kept: None  # or the kept copy hands the memory back each night and nothing is lost
        elif defect == "touches":
            act = agent.act
            agent.act = lambda senses: act(blind_to_owners(senses))
        elif defect == "sure":
            agent.forecast = lambda things, target: 1.0
        return agent

    return make
