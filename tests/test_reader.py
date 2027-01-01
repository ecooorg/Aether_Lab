"""The reader's worlds follow the true laws, and it is tied to no value, act or order of values. Needs torch."""

import random

import pytest

torch = pytest.importorskip("torch")

from island import physics, reader_worlds  # noqa: E402
from island.model import describe  # noqa: E402
from island.reader import Held, packed_weights, weights_of  # noqa: E402
from island.reader_model import EFFECTS, NODES, OFFSET, Reader  # noqa: E402
from island.reader_net import asked, cuts, laid_out, worlds  # noqa: E402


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


def test_numpy_alone_says_what_the_network_says(tmp_path):
    torch.manual_seed(4)
    net = Reader(32, turns=2).half().float().eval()
    torch.save({"width": 32, "turns": 2, "state": net.state_dict()}, tmp_path / "net.pt")
    packed_weights(tmp_path / "net.pt", tmp_path / "net.npz")
    pool, cut, compared = worlds(3, torch.device("cpu"), 0.5), 120, 0
    b = laid_out(pool, pool["two"], torch.full((3,), cut))
    with torch.no_grad():
        shares = net(b).softmax(-1)
    for n in range(3):
        context = []
        for at in range(cut):
            if b["valid"][n, at]:
                x, y = pool["x"][n, at].tolist(), pool["y"][n, at].tolist()
                slots = (0, 3) if x[3] >= 0 else (0,)
                old = tuple(tuple(x[slot:slot + 3]) for slot in slots)
                new = tuple(tuple(y[slot:slot + 3]) if y[slot] >= 0 else None for slot in slots)
                context.append((int(pool["act"][n, at]), tuple(v for v in x if v >= 0), describe(old, new)))
        held = Held(weights_of(str(tmp_path / "net.npz")), context)
        for asked_ in range(b["qact"].shape[1]):
            act = int(b["qact"][n, asked_])
            if act in held.acts:
                flat = tuple(v - OFFSET[place % 3] for place, v in enumerate(b["qx"][n, asked_].tolist()) if v >= 0)
                _, told = held.shares(act, [flat])
                assert abs(told[0, 0] - shares[n, asked_, act]) < 0.02
                assert abs(told[0, -1] - shares[n, asked_, -1]) < 0.02
                compared += 1
    assert compared > 50


def test_the_theorist_asks_the_reader(tmp_path, monkeypatch):
    from island.physics import Laws, Thing
    from island.theorist import Theorist

    torch.manual_seed(2)
    torch.save({"width": 32, "turns": 2, "state": Reader(32, turns=2).state_dict()}, tmp_path / "net.pt")
    packed_weights(tmp_path / "net.pt", tmp_path / "net.npz")
    base = {"hard", "hindsight", "hunger"}
    monkeypatch.setenv("AETHER_READER", str(tmp_path / "none.npz"))
    with pytest.raises(ValueError, match="AETHER_READER"):
        Theorist(1, base | {"reader"})
    monkeypatch.setenv("AETHER_READER", str(tmp_path / "net.npz"))
    agents = [Theorist(1, base | own) for own in (set(), {"reader"}, {"blend"})]
    laws, dice = Laws(4), random.Random(3)
    thing = lambda: Thing(dice.randrange(6), dice.randrange(4), dice.randrange(5))  # noqa: E731
    acts = [("strike", thing(), thing()) for _ in range(25)] + [("heat", thing()) for _ in range(12)]
    for verb, *old in acts:
        new = laws.apply(verb, *old)[: len(old)]
        for agent in agents:
            agent.model.note(verb, tuple(old), tuple(new))
    plain, reading, blending = agents
    for _ in range(20):
        pair = thing(), thing()
        if plain.model.tried("strike", *pair):
            continue
        shares = reading.model.read("strike", pair)
        assert 0 < sum(shares.values()) <= 1.0001
        assert reading.apply("strike", *pair) == plain.apply("strike", *pair)
        said = blending.apply("strike", *pair)
        both = blending.model.view().outcomes("strike", tuple(v for t in pair for v in t))
        half = {k: 0.5 * both.get(k, 0) + 0.5 * shares.get(k, 0) for k in {**both, **shares}}
        assert half[tuple(said[:2])] == pytest.approx(max(half.values()), abs=1e-3)
    made = plain.apply("heat", thing())[0]
    assert reading.reckoned((thing(), thing()), made) <= plain.reckoned((thing(), thing()), made) + 1


def test_grown_islands_keep_the_sorts_of_laws_and_all_their_kinds():
    torch.manual_seed(1)
    w = reader_worlds.grown_island(60, torch.device("cpu"))
    life = reader_worlds.lived(w, 200)
    for act in range(3):
        assert ((life["act"] == act) & (life["effect"] >= 0)).any(1).all()
    brittle = w["allow"][:, 0, 0, 0, 1]  # what shatters by itself: some natural shapes, never all
    natural = w["natural"][:, 1]
    assert ((brittle & natural).any(1) & (~brittle & natural).any(1)).all()
