"""The reader: a small network that reads all that was seen of a world and says what an act never tried will do.

It is tied to no world: a value is known to it only by where it was met ("the surface that this struck thing and that
glued thing have in common"), never by its number, and so are acts and effects. So the same weights read a world with
other values and other acts. Values, acts, effects and observations each have a state; in turns the observations read
the states of what they are made of, and every value, effect and act reads the observations it was part of. A question
is then answered from these states and from the observations most like it. One answer is always "something not yet
seen here".

It knows nothing of the island's laws. Training is in `reader_net.py`. Needs torch. Written by the assistant.
"""

import torch
from torch import nn

OFFSET = (0, 16, 30)  # where the values of each feature stand among the value nodes of a training world
NODES, EFFECTS = 52, 48  # value nodes and effect nodes of a training world (the first ones: nothing, for each act)


def mlp(inside: int, width: int, out: int) -> nn.Sequential:
    return nn.Sequential(nn.Linear(inside, width), nn.GELU(), nn.Linear(width, out))


def gathered(states: torch.Tensor, index: torch.Tensor) -> torch.Tensor:
    """states (batch, nodes, width) at index (batch, ...); zeros where the index is -1."""
    size, width = states.shape[0], states.shape[2]
    flat = index.clamp(min=0).reshape(size, -1, 1).expand(-1, -1, width)
    return states.gather(1, flat).reshape(*index.shape, width) * (index >= 0)[..., None]


class Pool(nn.Module):
    """Every node reads the observations that point to it, each as strongly as the observation itself says."""

    def __init__(self, width: int, heads: int, places: int):
        super().__init__()
        self.heads = heads
        self.value = nn.Linear(width, width * places)
        self.strength = nn.Linear(width, heads * places)
        self.update = mlp(2 * width + heads, 2 * width, width)
        self.norm = nn.LayerNorm(width)
        self.places = places

    def forward(self, states, seen, index):
        """states (batch, nodes, width), seen (batch, k, width), index (batch, k, places): a node or -1."""
        size, nodes, width = states.shape
        k, places, heads = index.shape[1], self.places, self.heads
        value = self.value(seen).reshape(size, k * places, heads, width // heads)
        weight = self.strength(seen).clamp(-6, 6).exp().reshape(size, k * places, heads)
        weight = weight * (index >= 0).reshape(size, -1, 1)
        at = index.clamp(min=0).reshape(size, -1, 1)
        total = torch.zeros(size, nodes, heads, device=seen.device).scatter_add(1, at.expand(-1, -1, heads), weight)
        flat = (value * weight[..., None]).reshape(size, k * places, width)
        summed = torch.zeros(size, nodes, width, device=seen.device).scatter_add(1, at.expand(-1, -1, width), flat)
        mean = (summed.reshape(size, nodes, heads, -1) / (total[..., None] + 1e-4)).reshape(size, nodes, width)
        return self.norm(states + self.update(torch.cat([states, mean, torch.log1p(total)], -1)))


class Reader(nn.Module):
    def __init__(self, width: int = 128, heads: int = 4, turns: int = 4):
        super().__init__()
        self.width, self.heads, self.turns = width, heads, turns
        self.feature = nn.Embedding(3, width)
        self.act = nn.Linear(1, width)
        self.effect = mlp(2 + 18 + 1, width, width)
        self.placed = nn.ModuleList(nn.ModuleList(nn.Linear(width, width, bias=False) for _ in range(6))
                                    for _ in range(turns + 1))
        self.fixed = nn.ModuleList(nn.ModuleList(nn.Linear(width, width, bias=False) for _ in range(6))
                                   for _ in range(turns))
        self.start = nn.Linear(5, width)
        self.seen = nn.ModuleList(mlp(4 * width, 2 * width, width) for _ in range(turns))
        self.seen_norm = nn.ModuleList(nn.LayerNorm(width) for _ in range(turns))
        self.to_values = nn.ModuleList(Pool(width, heads, 6) for _ in range(turns))
        self.to_effects = nn.ModuleList(Pool(width, heads, 1) for _ in range(turns))
        self.to_acts = nn.ModuleList(Pool(width, heads, 1) for _ in range(turns))
        self.tell = nn.ModuleList(mlp(3 * width, width, width) for _ in range(turns))
        self.question = mlp(2 * width + 4, 2 * width, width)
        self.key, self.ask, self.have = nn.Linear(width, width), nn.Linear(width, width), nn.Linear(width, width)
        self.alike = nn.Linear(8, heads)
        self.after = mlp(2 * width, 2 * width, width)
        self.score = nn.Sequential(nn.Linear(3 * width, 2 * width), nn.GELU(), nn.Linear(2 * width, 1))
        self.unseen = mlp(2 * width, width, 1)

    def read(self, b: dict) -> dict:
        """The states of a world after reading its observations."""
        size = len(b["act"])
        values = self.feature(b["kind"])  # (batch, nodes, width)
        acts = self.act(b["two"][..., None].float())
        effects = self.effect(b["told"]) + gathered(acts, b["eact"])
        there = b["valid"][..., None]
        x = torch.where(there, b["x"], -1)
        act, effect = torch.where(b["valid"], b["act"], -1), torch.where(b["valid"], b["effect"], -1)
        seen = self.start(torch.cat([b["both"], b["age"][..., None], b["quiet"][..., None]], -1))
        for turn in range(self.turns):
            parts = gathered(values, x)
            placed = sum(layer(parts[:, :, place]) for place, layer in enumerate(self.placed[turn]))
            news = torch.cat([seen, placed, gathered(acts, act), gathered(effects, effect)], -1)
            seen = self.seen_norm[turn](seen + self.seen[turn](news)) * there
            values = self.to_values[turn](values, seen, x)
            acts = self.to_acts[turn](acts, seen, act[..., None])
            effects = self.to_effects[turn](effects, seen, effect[..., None])
            given = gathered(values, b["fixed"])
            fixed = sum(layer(given[:, :, place]) for place, layer in enumerate(self.fixed[turn]))
            effects = effects + self.tell[turn](torch.cat([effects, fixed, gathered(acts, b["eact"])], -1))
        del size
        return {"values": values, "acts": acts, "effects": effects, "seen": seen}

    def met(self, held: dict, b: dict) -> tuple:
        """What it makes of each question before it answers, and the state of the act asked about."""
        size, q = b["qact"].shape
        width, heads = self.width, self.heads
        parts = gathered(held["values"], b["qx"])
        placed = sum(layer(parts[:, :, place]) for place, layer in enumerate(self.placed[-1]))
        act = gathered(held["acts"], b["qact"])
        state = self.question(torch.cat([placed, act, b["qboth"], b["qtwo"][..., None]], -1))
        same_act = (b["qact"][:, :, None] == b["act"][:, None]).float()
        same = ((b["qx"][:, :, None] == b["x"][:, None]) & (b["qx"][:, :, None] >= 0)).float()
        like = self.alike(torch.cat([same_act[..., None], same, same.sum(-1, keepdim=True) * same_act[..., None]], -1))
        key = self.key(held["seen"]).reshape(size, -1, heads, width // heads)
        ask = self.ask(state).reshape(size, q, heads, width // heads)
        weight = torch.einsum("bqhd,bkhd->bqkh", ask, key) / (width // heads) ** 0.5 + like
        weight = weight.masked_fill(~b["valid"][:, None, :, None], -1e4).softmax(2)
        have = self.have(held["seen"]).reshape(size, -1, heads, width // heads)
        read = torch.einsum("bqkh,bkhd->bqhd", weight, have).reshape(size, q, width)
        return state + self.after(torch.cat([state, read], -1)), act

    def answer(self, held: dict, b: dict) -> torch.Tensor:
        """Logits (batch, questions, effects + 1); the last one: an effect not seen so far."""
        state, act = self.met(held, b)
        q, effects, e = state.shape[1], held["effects"], held["effects"].shape[1]
        wide, options = state[:, :, None].expand(-1, -1, e, -1), effects[:, None].expand(-1, q, -1, -1)
        logits = self.score(torch.cat([wide, options, wide * options], -1))[..., 0]
        logits = logits.masked_fill(~self.possible(b), -1e4)
        return torch.cat([logits, self.unseen(torch.cat([state, act], -1))], -1)

    @staticmethod
    def possible(b: dict) -> torch.Tensor:
        """Effects of this act that would change these things, and that nothing happens."""
        mine = (b["eact"][:, None] == b["qact"][:, :, None]) & b["there"][:, None]
        x = b["qx"][:, :, None]  # (batch, questions, 1, 6)
        swapped = torch.cat([b["qx"][..., 3:], b["qx"][..., :3]], -1)[:, :, None]
        same, other = b["told"][:, None, :, 2:8] > 0, b["told"][:, None, :, 8:14] > 0
        kept = same | (other & (swapped == x)) | (~other & (b["fixed"][:, None] == x)) | (x < 0)
        gone = b["told"][:, None, :, :2].sum(-1) > 0
        return mine & (b["nothing"][:, None] | gone | ~kept.all(-1))

    def forward(self, b: dict) -> torch.Tensor:
        return self.answer(self.read(b), b)
