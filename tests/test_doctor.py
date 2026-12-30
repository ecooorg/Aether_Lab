from collections import Counter

from island import doctor
from island.bench import tasks
from island.physics import Laws


class Knows:
    """An agent that foretells every act rightly but always strikes the first thing with the second."""

    def __init__(self, laws):
        self.laws = laws

    def apply(self, verb, a, b=None):
        first, second, _ = self.laws.apply(verb, a, b)
        return first, second, "", 1.0

    def attempt(self, things, target, left):
        return "strike", 0, 1


def test_the_cause_is_told_against_a_true_chain():
    laws = Laws(3)
    held = {(0, 0), (1, 1), (2, 2), (3, 3), (4, 0), (0, 2)}
    set_ = tasks(laws, 3, held, count=12)
    failed = [task for task in set_ if not task.solved_by(Knows(laws).attempt, laws)]
    assert failed
    nothing_met = {doctor.cause(Knows(laws), task, laws, Counter())[0] for task in failed}
    assert nothing_met == {"law not met"}
    all_met = Counter({law: 1 for law in ("tool breaks", "shatter", "glue", "haft", "swell", "dry", "burn", "cast",
                                          "cook", "fire once")})
    assert {doctor.cause(Knows(laws), task, laws, all_met)[0] for task in failed} == {"not found"}
    text = doctor.told_of([{"tasks": 12, "failed": [{"cause": "not found", "law": "", "met": 0, "depth": 1,
                                                    "unseen": True}]}])
    assert "not found: 1" in text
