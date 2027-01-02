"""Made-up worlds the reader learns from, lived many at a time on a graphics card. Needs torch.

A world here is a table of rules: for every act up to `RULES` of them in order, each with the values it allows at every
place (colour, shape, surface of one thing or two) and what comes out. The first rule that fits acts. Three in ten are
worlds of the first island (`physics.py`, seeds no judge has); the others are drawn at random: other numbers of values,
acts, hidden kinds, rules and effects, materials that come in seasons, a law that turns. The far island's laws are not
among them and nothing here was copied from them, so the far island stays a world of another make.

The laws are used here, never by a learner. Written by the assistant (outside work).
"""

import torch

ACTS, RULES = 6, 7
MOST = (16, 14, 22)  # values that a feature can have here, natural and made
WIDE = max(MOST)
SAME, OTHER, FIXED = 0, 1, 2
HEAP = 44


def chosen(chance, like):
    return torch.rand(like.shape[0], device=like.device) < chance


def spread(size: int, classes: int, count: int, g) -> torch.Tensor:
    """(size, count): a class for every value, each class at least once, in random order (as `physics.Laws`)."""
    more = torch.randint(classes, (size, count - classes), device=g)
    drawn = torch.cat([torch.arange(classes, device=g).expand(size, -1), more], 1)
    return drawn.gather(1, torch.rand(size, count, device=g).argsort(1))


def empty(size: int, g) -> dict:
    return {
        "allow": torch.zeros(size, 2, ACTS, RULES, 6, WIDE, dtype=torch.bool, device=g),  # before, after the turn
        "on": torch.zeros(size, ACTS, RULES, dtype=torch.bool, device=g),
        "way": torch.zeros(size, ACTS, RULES, 6, dtype=torch.long, device=g),
        "value": torch.zeros(size, ACTS, RULES, 6, dtype=torch.long, device=g),
        "gone": torch.zeros(size, ACTS, RULES, 2, dtype=torch.bool, device=g),
        "two": torch.zeros(size, ACTS, dtype=torch.bool, device=g),
        "share": torch.zeros(size, ACTS, device=g),
        "natural": torch.zeros(size, 3, WIDE, dtype=torch.bool, device=g),
        "season": torch.zeros(size, 3, WIDE, dtype=torch.long, device=g),  # which season brings the value (0: each)
    }


def first_island(size: int, g) -> dict:
    """Worlds of `physics.Laws`, written as rules. The order of acts is strike, combine, heat, wet."""
    w = empty(size, g)
    hardness, thermal, nature = spread(size, 3, 4, g), spread(size, 4, 6, g), spread(size, 4, 5, g)
    after = thermal.clone()
    one = torch.rand(size, 6, device=g).argmax(1)
    other = (torch.rand(size, 6, device=g) * (thermal != thermal.gather(1, one[:, None]))).argmax(1)
    row = torch.arange(size, device=g)
    after[row, one], after[row, other] = thermal[row, other], thermal[row, one]
    shard, ingot, bound, fired, swollen, cooked, charred = 4, 5, 6, 5, 6, 7, 8
    w["allow"][:] = True
    w["two"][:, :2] = True
    w["share"][:, :4] = torch.tensor([0.37, 0.44, 0.13, 0.06], device=g)
    for f, natural in enumerate((6, 4, 5)):
        w["natural"][:, f, :natural] = True

    def shape(kind, made):
        out = torch.zeros(size, WIDE, dtype=torch.bool, device=g)
        out[:, :4] = hardness == kind
        out[:, 4:7] = made
        return out[:, None]

    def only(*values):
        out = torch.zeros(WIDE, dtype=torch.bool, device=g)
        out[list(values)] = True
        return out

    def rule(act, n, conditions, effects=(), gone=()):
        w["on"][:, act, n] = True
        for place, allowed in conditions.items():
            w["allow"][:, :, act, n, place] &= allowed
        for place, (way, value) in dict(effects).items():
            w["way"][:, act, n, place] = way
            w["value"][:, act, n, place] = value
        for slot in gone:
            w["gone"][:, act, n, slot] = True

    def surface(kind):
        out = torch.zeros(size, WIDE, dtype=torch.bool, device=g)
        out[:, :5] = nature == kind
        return out[:, None]

    def heat(kind):
        out = torch.zeros(size, 2, WIDE, dtype=torch.bool, device=g)
        out[:, 0, :6], out[:, 1, :6] = thermal == kind, after == kind
        return out

    plain = ~only(fired, swollen)
    rule(0, 0, {1: shape(2, False), 2: plain}, {1: (FIXED, shard)})
    broken = {4: shape(2, False), 5: plain}
    for n, tool in enumerate(({2: only(fired)}, {1: only(4, 5, 6)}, {1: shape(1, True), 2: ~only(swollen)}), 1):
        rule(0, n, {**tool, **broken}, {4: (FIXED, shard)})
    rule(1, 0, {2: surface(0), 4: ~only(bound)}, {0: (OTHER, 0), 1: (FIXED, bound), 2: (OTHER, 0)}, (1,))
    rule(1, 1, {1: only(shard), 5: surface(1)}, {1: (FIXED, bound), 2: (OTHER, 0)}, (1,))
    rule(3, 0, {2: surface(1)}, {2: (FIXED, swollen)})
    rule(2, 0, {2: surface(2)}, {2: (FIXED, cooked)})
    rule(2, 1, {2: only(swollen)}, {2: (FIXED, (nature == 1).long().argmax(1))})
    rule(2, 2, {0: heat(0), 2: ~only(charred)}, {2: (FIXED, charred)})
    rule(2, 3, {0: heat(1), 1: ~only(ingot)}, {1: (FIXED, ingot)})
    rule(2, 4, {0: heat(3), 2: ~only(fired)}, {2: (FIXED, fired)})
    return w


def grown_island(size: int, g) -> dict:
    """The first island's sorts of laws with any number of materials, which come by seasons: 6 to 14 colours, 4 to 10
    shapes, 5 to 14 surfaces, every kind dealt by chance and liked differently by each season."""
    w, row, ids = empty(size, g), torch.arange(size, device=g), torch.arange(WIDE, device=g)
    count = torch.stack([torch.randint(a, b + 1, (size,), device=g) for a, b in ((6, 14), (4, 10), (5, 14))], 1)
    w["natural"] = ids < count[:, :, None]
    w["season"] = torch.randint(1, 4, (size, 3, WIDE), device=g) * (torch.rand(size, 3, WIDE, device=g) < 0.95)
    w["season"] *= chosen(0.85, row)[:, None, None]
    w["two"][:, :2] = True
    w["share"][:, :4] = torch.tensor([0.37, 0.44, 0.13, 0.06], device=g)
    w["allow"][:] = True

    def dealt(f, classes):
        liking = torch.rand(size, 4, classes, device=g).clamp(min=1e-6).log().neg() ** 1.5
        leaning = liking.gather(1, w["season"][:, f, :, None].expand(-1, -1, classes)).reshape(-1, classes)
        drawn = torch.multinomial(leaning, 1).reshape(size, WIDE)
        first = torch.rand(size, WIDE, device=g).masked_fill(~w["natural"][:, f], 2.0).argsort(1).argsort(1)
        return torch.where(first < classes, first, drawn).masked_fill(~w["natural"][:, f], -1)

    thermal, hardness, nature = dealt(0, 4), dealt(1, 3), dealt(2, 4)
    after = thermal.clone()
    one = torch.rand(size, WIDE, device=g).masked_fill(~w["natural"][:, 0], -1.0).argmax(1)
    differs = (thermal != thermal.gather(1, one[:, None])) & w["natural"][:, 0]
    other = (torch.rand(size, WIDE, device=g) * differs).argmax(1)
    after[row, one], after[row, other] = thermal[row, other], thermal[row, one]
    shard, ingot, bound = (count[:, 1] + n for n in range(3))
    fired, swollen, cooked, charred = (count[:, 2] + n for n in range(4))

    def only(*values):
        return torch.stack([ids == value[:, None] for value in values]).any(0)

    def rule(act, n, conditions, effects=(), gone=()):
        w["on"][:, act, n] = True
        for place, allowed in conditions.items():
            w["allow"][:, :, act, n, place] &= allowed if allowed.dim() == 3 else allowed[:, None]
        for place, (way, value) in dict(effects).items():
            w["way"][:, act, n, place] = way
            w["value"][:, act, n, place] = value
        for slot in gone:
            w["gone"][:, act, n, slot] = True

    def heat(kind):
        return torch.stack([thermal == kind, after == kind], 1)

    brittle, plain = hardness == 2, ~only(fired, swollen)
    rule(0, 0, {1: brittle, 2: plain}, {1: (FIXED, shard)})
    for n, tool in enumerate(({2: only(fired)}, {1: only(shard, ingot, bound)},
                              {1: (hardness == 1) | only(shard, ingot, bound), 2: ~only(swollen)}), 1):
        rule(0, n, {**tool, 4: brittle, 5: plain}, {4: (FIXED, shard)})
    rule(1, 0, {2: nature == 0, 4: ~only(bound)}, {0: (OTHER, 0), 1: (FIXED, bound), 2: (OTHER, 0)}, (1,))
    rule(1, 1, {1: only(shard), 5: nature == 1}, {1: (FIXED, bound), 2: (OTHER, 0)}, (1,))
    rule(3, 0, {2: nature == 1}, {2: (FIXED, swollen)})
    rule(2, 0, {2: nature == 2}, {2: (FIXED, cooked)})
    rule(2, 1, {2: only(swollen)}, {2: (FIXED, (nature == 1).long().argmax(1))})
    rule(2, 2, {0: heat(0), 2: ~only(charred)}, {2: (FIXED, charred)})
    rule(2, 3, {0: heat(1), 1: ~only(ingot)}, {1: (FIXED, ingot)})
    rule(2, 4, {0: heat(3), 2: ~only(fired)}, {2: (FIXED, fired)})
    return w


def any_world(size: int, g, skew: float = 0.0) -> dict:
    """Worlds drawn at random: hidden kinds of values that several acts share, and rules over them. In a share `skew`
    of them new materials come mostly by seasons, and each season has its own favourite kinds: what the old ones did
    says less about the new ones."""
    w, row = empty(size, g), torch.arange(size, device=g)
    ids = torch.arange(WIDE, device=g)
    kinds = 2  # partitions of the values of each feature into hidden kinds
    made_from, top = [], []
    member = torch.zeros(size, 2, 3, kinds, 6, WIDE, dtype=torch.bool, device=g)  # turn, feature, partition, class
    skewed = chosen(skew, row)
    favoured = torch.randint(1, 4, (size, 3, WIDE), device=g) * (torch.rand(size, 3, WIDE, device=g) < 0.95)
    for f, (least, most, made) in enumerate(((4, 14, 1), (3, 10, 4), (4, 14, 7))):
        natural = torch.randint(least, most + 1, (size,), device=g)
        new = torch.randint(0 if f == 0 else 1, made + 1, (size,), device=g)
        made_from.append(natural)
        top.append(natural + new)
        w["natural"][:, f] = ids < natural[:, None]
        for k in range(kinds):
            classes = torch.randint(2, 6, (size, 1), device=g)
            order = torch.where(ids < natural[:, None], torch.rand(size, WIDE, device=g), 9.0).argsort(1).argsort(1)
            drawn = torch.where(order < classes, order, (torch.rand(size, WIDE, device=g) * classes).long())
            liking = torch.rand(size, 4, 5, device=g).clamp(min=1e-6).log().neg() ** 3  # a few kinds lead each season
            liking = liking * (torch.arange(5, device=g) < classes)[:, None]
            leaning = torch.multinomial(liking.gather(1, favoured[:, f, :, None].expand(-1, -1, 5)).reshape(-1, 5), 1)
            drawn = torch.where(skewed[:, None], leaning.reshape(size, WIDE), drawn)
            own = (ids >= natural[:, None]) & chosen(0.5, row)[:, None]
            drawn = torch.where(own, torch.full_like(drawn, 5), drawn)  # made values are often of no kind
            turned = drawn.clone()
            weight = torch.rand(size, WIDE, device=g) * (ids < natural[:, None])
            a = weight.argmax(1)
            b = (weight * (drawn != drawn.gather(1, a[:, None]))).argmax(1)
            turned[row, a], turned[row, b] = drawn[row, b], drawn[row, a]
            there = ids < top[f][:, None]
            for t, kind in enumerate((drawn, turned)):
                member[:, t, f, k] = (kind[:, None] == torch.arange(6, device=g)[:, None]) & there[:, None]
        w["season"][:, f] = torch.randint(1, 4, (size, WIDE), device=g) * (torch.rand(size, WIDE, device=g) < 0.9)
    w["season"] *= chosen(0.5, row)[:, None, None]
    w["season"] = torch.where(skewed[:, None, None], favoured, w["season"])
    acts = torch.randint(3, ACTS + 1, (size, 1), device=g)
    w["two"] = torch.rand(size, ACTS, device=g) < 0.5
    w["two"][:, 0] = True
    w["share"] = (torch.rand(size, ACTS, device=g) + 0.15) * (torch.arange(ACTS, device=g) < acts) * (1 + w["two"])
    w["on"] = torch.arange(RULES, device=g) < torch.randint(1, 6, (size, ACTS, 1), device=g)
    shape = (size, ACTS, RULES)
    places = torch.where(w["two"][..., None], 6, 3)
    # conditions: one to three places, each a hidden kind, now and then a single value or all but one
    want = 1 + (torch.rand(shape, device=g) < 0.65).long() + (torch.rand(shape, device=g) < 0.25).long()
    order = torch.rand(*shape, 6, device=g) + (torch.arange(6, device=g) >= places[..., None]) * 9.0
    asked = order.argsort(-1).argsort(-1) < want[..., None]
    tops, naturals = torch.stack(top, 1), torch.stack(made_from, 1)
    for place in range(6):
        f = place % 3
        k, c = torch.randint(kinds, shape, device=g), torch.randint(5, shape, device=g)
        at = row[:, None, None].expand(shape)
        some = member[at, :, f, k, c]  # (size, acts, rules, turn, values)
        some = torch.where(some.any(-1).all(-1)[..., None, None], some, member[at, :, f, k, 0])
        single = (torch.rand(shape, device=g) * tops[:, f, None, None]).long()
        single = torch.where(torch.rand(shape, device=g) < 0.7,
                             naturals[:, f, None, None] + (torch.rand(shape, device=g)
                                                           * (tops - naturals)[:, f, None, None]).long(), single)
        alone = (single.clamp(max=WIDE - 1)[..., None] == ids)[..., None, :].expand_as(some)
        how = torch.rand(shape, device=g)[..., None, None]
        allowed = torch.where(how < 0.78, some, torch.where(how < 0.9, ~alone, alone))
        allowed = allowed | ~asked[..., place, None, None]
        w["allow"][:, :, :, :, place] = allowed.permute(0, 3, 1, 2, 4)
    # effects: one or two features of a thing become something; a thing may be used up
    target = torch.randint(2, shape, device=g) * w["two"][..., None]
    both = torch.rand(shape, device=g) < 0.3
    main = torch.randint(3, shape, device=g)
    main = torch.where((main == 0) & (torch.rand(shape, device=g) < 0.7), 1 + torch.randint(2, shape, device=g), main)
    second = (main + 1 + torch.randint(2, shape, device=g)) % 3
    for f in range(3):
        for slot in (0, 1):
            hit = (target == slot) & ((main == f) | (both & (second == f)))
            new = tops - naturals
            to = naturals[:, f, None, None] + (torch.rand(shape, device=g) * new[:, f, None, None]).long()
            old = (torch.rand(shape, device=g) * naturals[:, f, None, None]).long()
            to = torch.where((new[:, f, None, None] == 0) | (torch.rand(shape, device=g) < 0.15), old, to)
            other = w["two"][..., None] & (torch.rand(shape, device=g) < 0.25)
            w["way"][..., 3 * slot + f] = torch.where(hit, torch.where(other, OTHER, FIXED), SAME)
            w["value"][..., 3 * slot + f] = to.clamp(max=WIDE - 1)
    used = (torch.rand(shape, device=g) < 0.35) & w["two"][..., None]
    for slot in (0, 1):
        w["gone"][..., slot] = used & (target != slot)
    return w


def mixed(size: int, g, first: float = 0.3, skew: float = 0.0, grown: float = 0.0) -> dict:
    a, b = max(1, int(size * first)), int(size * grown)
    parts = [first_island(a, g), *([grown_island(b, g)] if b else []), any_world(size - a - b, g, skew)]
    return {key: torch.cat([part[key] for part in parts]) for key in parts[0]}


def applied(w: dict, act: torch.Tensor, x: torch.Tensor, turned: torch.Tensor) -> tuple:
    """(what the things become, -1 where nothing is; the rule that acted, -1 when nothing came of it)."""
    row = torch.arange(len(act), device=act.device)
    masks = w["allow"][row, turned.long(), act]  # (size, rules, places, values)
    value = x.clamp(min=0)[:, None, :, None].expand(-1, RULES, -1, 1)
    fits = (masks.gather(3, value)[..., 0] | (x < 0)[:, None]).all(-1) & w["on"][row, act]
    n = fits.long().argmax(1)
    way, fixed = w["way"][row, act, n], w["value"][row, act, n]
    swapped = torch.cat([x[:, 3:], x[:, :3]], 1)
    y = torch.where(way == SAME, x, torch.where(way == OTHER, swapped, fixed))
    y = torch.where(w["gone"][row, act, n].repeat_interleave(3, 1), -1, y)
    y = torch.where((x < 0) | ~fits.any(1)[:, None], x, y)
    return y, torch.where((y != x).any(1), n, -1)


def things(w: dict, count: int, season: torch.Tensor) -> torch.Tensor:
    """(size, count, 3): natural things of this season."""
    size, out = len(season), []
    for f in range(3):
        fits = w["natural"][:, f] & ((w["season"][:, f] == 0) | (w["season"][:, f] == season[:, None]))
        fits = torch.where(fits.any(1)[:, None], fits, w["natural"][:, f])
        out.append(torch.multinomial(fits.float(), count, replacement=True))
    return torch.stack(out, -1).reshape(size, count, 3)


def lived(w: dict, steps: int) -> dict:
    """A made-up life on every world: acts on a changing heap of things. `group` names an effect as it can be told."""
    g, size = w["on"].device, len(w["on"])
    row = torch.arange(size, device=g)
    heap = things(w, HEAP, torch.ones(size, dtype=torch.long, device=g))
    turn = torch.where(chosen(0.35, row), torch.randint(steps // 8, steps, (size,), device=g), steps + 1)
    log = {"act": [], "x": [], "y": [], "rule": []}
    for step in range(steps):
        season = torch.full((size,), 1 + 3 * step // steps, device=g)
        act = torch.multinomial(w["share"], 1)[:, 0]
        a = torch.randint(HEAP, (size,), device=g)
        b = (a + torch.randint(1, HEAP, (size,), device=g)) % HEAP
        two = w["two"][row, act]
        x = torch.cat([heap[row, a], torch.where(two[:, None], heap[row, b], -1)], 1)
        y, rule = applied(w, act, x, step >= turn)
        for key, value in zip(log, (act, x, y, rule), strict=True):
            log[key].append(value)
        fresh = things(w, 3, season)
        # most new things stay, a used one is replaced, and the heap is stirred so that it does not run out of nature
        stays = chosen(0.8, row)[:, None]
        heap[row, a] = torch.where((y[:, :1] >= 0) & stays, y[:, :3], fresh[:, 0])
        new = torch.where(two[:, None] & (y[:, 3:4] >= 0) & stays, y[:, 3:], fresh[:, 1])
        heap[row, b] = torch.where(two[:, None], new, heap[row, b])
        again = torch.randint(HEAP, (size,), device=g)
        heap[row, again] = torch.where(chosen(0.5, row)[:, None], fresh[:, 2], heap[row, again])
    out = {key: torch.stack(value, 1) for key, value in log.items()}
    at = row[:, None].expand(-1, steps)
    out["effect"] = named(w, at, out["act"], out["x"], out["y"], out.pop("rule"))
    return out


def named(w: dict, at: torch.Tensor, act: torch.Tensor, x: torch.Tensor, y: torch.Tensor, rule: torch.Tensor):
    """A number for the effect of each act in the worlds `at`, as it can be told from outside; -1: nothing came of it.

    The same effect looks different where a place already had the value it is given (`second.effects_of`); two rules
    with one effect look alike."""
    g, ruled = act.device, rule.clamp(min=0)
    way, value, gone = w["way"][at, act, ruled], w["value"][at, act, ruled], w["gone"][at, act, ruled]
    already = (way == FIXED) & (y == x) & (x >= 0)
    code = torch.where(way == FIXED, 2 + value, way)
    power = (WIDE + 2) ** torch.arange(6, device=g)
    key = (code * power).sum(-1) * 64 + (already * (2 ** torch.arange(6, device=g))).sum(-1)
    key = (key * 4 + gone[..., 0] * 2 + gone[..., 1]) * ACTS + act
    return torch.where(rule < 0, -1, key)
