"""The reader's worlds follow the true laws, and it is tied to no value, act or order of values. Needs torch."""

import random

import pytest

torch = pytest.importorskip("torch")

from island import physics, reader_worlds  # noqa: E402
from island.reader_model import EFFECTS, NODES, OFFSET, Reader  # noqa: E402
from island.reader_net import asked, cuts, worlds  # noqa: E402


def test_the_rules_of_the_first_island_are_its_laws():
    size, g = 60, torch.device("cpu")
    torch.manual_seed(3)
    w = reader_worlds.first_island(size, g)
    torch.manual_seed(3)
    drawn = [reader_worlds.spread(size, kinds, count, g) for kinds, count in ((3, 4), (4, 6), (4, 5))]
    names = (("soft", "hard", "brittle"), ("burns", "melts", "inert", "hardens"),
             ("sticky", "porous", "edible", "plain"))
    dice, laws = random.Random(1), []
    for n in range(size):
        law = physics.Laws(0)
        law.hardness, law.thermal, law.nature = (
            [names[f][kind] for kind in drawn[f][n].tolist()] for f in range(3))
        laws.append(law)
    for _ in range(25):
        acts = [dice.randrange(4) for _ in laws]
        pairs = [[physics.Thing(dice.randrange(6), dice.randrange(7), dice.randrange(9)) for _ in "ab"] for _ in laws]
        x = torch.tensor([[*a, *(b if act < 2 else (-1,) * 3)] for act, (a, b) in zip(acts, pairs, strict=True)])
        y, _ = reader_worlds.applied(w, torch.tensor(acts), x, torch.zeros(size, dtype=torch.bool))
        for law, act, (a, b), made in zip(laws, acts, pairs, y.tolist(), strict=True):
            one, two, _ = law.apply(physics.VERBS[act], a, b if act < 2 else None)
            assert made == [*one, *(two or (-1,) * 3)]


def test_every_answer_is_open_and_numbers_do_not_matter():
    torch.manual_seed(5)
    pool = worlds(8, torch.device("cpu"), 0.5)
    b = asked(pool, torch.arange(8))
    options = Reader.possible(b)
    known = b["label"] < EFFECTS
    assert known.any() and options.gather(2, b["label"].clamp(max=EFFECTS - 1)[..., None])[..., 0][known].all()
    net = Reader(32, turns=2).eval()
    order = torch.cat([start + torch.randperm(end - start) for start, end in zip(
        OFFSET, (*OFFSET[1:], NODES), strict=True)])  # other numbers for the values of each feature
    other = {**b, **{key: torch.where(b[key] >= 0, order[b[key].clamp(min=0)], -1) for key in ("x", "fixed", "qx")}}
    with torch.no_grad():
        assert torch.allclose(net(b), net(other), atol=1e-3)
    assert cuts(50, torch.device("cpu")).min() >= 5
