"""The intuition network itself and how a question is laid out for it. Needs numpy and torch.

It knows nothing of the island's laws: a learner may use it (`intuit.py`). Training and judging are in
`intuition_net.py`.
"""

import numpy as np
import torch
from torch import nn

from .intuition import SLOT, VALUES, WIDTH

K, C = 224, 10  # observations and candidates of a verb that the network is built for
NATURAL = {1: 4, 2: 5}  # feature -> number of its natural values


def packed(examples: list, k: int, c: int, q: int) -> dict[str, np.ndarray]:
    size = len(examples)
    out = {
        "cv": np.zeros((size, k), np.int64), "cx": np.full((size, k, 6), -1, np.int64),
        "cl": np.full((size, k), -1, np.int64), "cd": np.zeros((size, k, WIDTH), np.float32),
        "cn": np.zeros((size, k), np.int64), "cand": np.zeros((size, 4, c, WIDTH), np.float32),
        "have": np.zeros((size, 4, c), bool), "qv": np.zeros((size, q), np.int64),
        "qx": np.full((size, q, 6), -1, np.int64), "ql": np.full((size, q), -1, np.int64),
        "there": np.zeros((size, q), bool),
    }
    for b, example in enumerate(examples):
        context = example["context"][-k:]
        for i, (verb, flat, label, bits) in enumerate(context):
            out["cv"][b, i], out["cl"][b, i], out["cn"][b, i] = verb, label, len(context) - 1 - i
            out["cx"][b, i, : len(flat)] = flat
            out["cd"][b, i, bits] = 1
        for verb, candidates in enumerate(example["candidates"]):
            for n, bits in enumerate(candidates[:c]):
                out["cand"][b, verb, n, bits] = 1
                out["have"][b, verb, n] = True
        for j, (verb, flat, label) in enumerate(example["queries"][:q]):
            out["qv"][b, j], out["there"][b, j] = verb, True
            out["qx"][b, j, : len(flat)] = flat
            if label is not None and label < c:
                out["ql"][b, j] = label
    return out


def made_of(x: torch.Tensor) -> torch.Tensor:
    """What of a thing can be told apart from world to world: the made values, the cave's colour, presence."""
    out = []
    for slot in (0, 1):
        colour, shape, surface = x[..., 3 * slot], x[..., 3 * slot + 1], x[..., 3 * slot + 2]
        out += [colour >= 0, colour == 5]
        out += [shape == v for v in (4, 5, 6)]
        out += [surface == v for v in (5, 6, 7, 8)]
    return torch.stack(out, -1).float()


def own_of(verb: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
    both = (x[..., :3] == x[..., 3:]) & (x[..., 3:] >= 0)
    return torch.cat([nn.functional.one_hot(verb, 4).float(), made_of(x), both.float()], -1)


OWN = 4 + 18 + 3
PAIR = OWN + OWN + WIDTH + 12 + 4 + 3


def mlp(inside: int, width: int, out: int) -> nn.Sequential:
    return nn.Sequential(nn.Linear(inside, width), nn.GELU(), nn.Linear(width, out))


class Net(nn.Module):
    """Every observation is told as it stands to the question; candidates gather the observations that showed them."""

    def __init__(self, width: int = 64, heads: int = 4):
        super().__init__()
        self.width, self.heads = width, heads
        self.first = nn.Sequential(nn.Linear(PAIR, width), nn.GELU(), nn.Linear(width, width), nn.GELU())
        self.all_att = nn.ModuleList(nn.Linear(width, heads) for _ in range(2))
        self.all_val = nn.ModuleList(nn.Linear(width, width) for _ in range(2))
        self.own_att = nn.ModuleList(nn.Linear(width, heads) for _ in range(2))
        self.own_val = nn.ModuleList(nn.Linear(width, width) for _ in range(2))
        self.again = mlp(3 * width, width, width)
        self.cand = mlp(WIDTH, width, width)
        self.score = nn.Sequential(nn.Linear(2 * (width + heads) + 2 * width + width + OWN + 4, 2 * width), nn.GELU(),
                                   nn.Linear(2 * width, width), nn.GELU(), nn.Linear(width, 1))

    def pairs(self, b: dict) -> torch.Tensor:
        q, k = b["qv"].shape[1], b["cv"].shape[1]
        qx = b["qx"][:, :, None, :].expand(-1, -1, k, -1)
        cx = b["cx"][:, None, :, :].expand(-1, q, -1, -1)
        same = [(qx[..., 3 * s + f] == cx[..., 3 * t + f]) & (qx[..., 3 * s + f] >= 0)
                for f in range(3) for s in (0, 1) for t in (0, 1)]
        desc = b["cd"][:, None, :, :].expand(-1, q, -1, -1)
        for slot in (0, 1):  # a natural surface that came out, met again in the question
            start = slot * SLOT + 2 + 2 * (2 + VALUES) + 2
            fixed = desc[..., start : start + NATURAL[2]]
            for s in (0, 1):
                value = qx[..., 3 * s + 2]
                there = fixed.gather(-1, value.clamp(0, NATURAL[2] - 1)[..., None])[..., 0]
                same.append((there > 0) & (value >= 0) & (value < NATURAL[2]))
        verb_same = b["qv"][:, :, None] == b["cv"][:, None, :]
        age = torch.log1p(b["cn"].float()) / 6
        extra = torch.stack([verb_same.float(), age[:, None, :].expand(-1, q, -1),
                             (b["cl"] == 0).float()[:, None, :].expand(-1, q, -1)], -1)
        return torch.cat([
            own_of(b["qv"], b["qx"])[:, :, None, :].expand(-1, -1, k, -1),
            own_of(b["cv"], b["cx"])[:, None, :, :].expand(-1, q, -1, -1),
            desc, torch.stack(same, -1).float(), extra,
        ], -1)

    def forward(self, b: dict) -> torch.Tensor:
        """Logits (batch, questions, candidates); candidates that are not there get the smallest logit."""
        size, q = b["qv"].shape
        k, c, heads, width = b["cv"].shape[1], b["cand"].shape[2], self.heads, self.width
        valid = (b["cl"] >= 0)[:, None, :].expand(-1, q, -1)
        verb_same = (b["qv"][:, :, None] == b["cv"][:, None, :]) & valid
        member = verb_same[:, :, None, :] & (b["cl"][:, None, None, :] == torch.arange(c, device=b["cl"].device)
                                             [None, None, :, None])
        member = member.float()  # (batch, q, c, k)
        h = self.first(self.pairs(b))  # (batch, q, k, width)
        gathered, owned, strength = [], [], []
        for turn in range(2):
            att = self.all_att[turn](h).masked_fill(~valid[..., None], -1e4).softmax(2)
            val = self.all_val[turn](h).reshape(size, q, k, heads, width // heads)
            g = (att[..., None] * val).sum(2).reshape(size, q, width)
            weight = self.own_att[turn](h).clamp(-6, 6).exp()  # (batch, q, k, heads)
            total = torch.einsum("bqck,bqkh->bqch", member, weight)
            val = self.own_val[turn](h).reshape(size, q, k, heads, width // heads)
            p = torch.einsum("bqck,bqkhd->bqchd", member, weight[..., None] * val) / (total[..., None] + 1e-4)
            gathered.append(g[:, :, None, :].expand(-1, -1, c, -1))
            owned.append(p.reshape(size, q, c, width))
            strength.append(torch.log1p(total))
            if turn == 0:
                mine = torch.einsum("bqck,bqcd->bqkd", member, owned[0])  # what the group of this observation shows
                h = h + self.again(torch.cat([h, g[:, :, None, :].expand(-1, -1, k, -1), mine], -1))
        verb = b["qv"][:, :, None, None]
        cand = b["cand"].gather(1, verb.expand(-1, -1, c, WIDTH))
        have = b["have"].gather(1, verb[..., 0].expand(-1, -1, c))
        count = member.sum(-1)
        n_ctx = verb_same.sum(-1).float()[:, :, None].expand(-1, -1, c)
        nil = torch.zeros(c, device=count.device)
        nil[0] = 1
        numbers = torch.stack([torch.log1p(count), count / (n_ctx + 1), torch.log1p(n_ctx) / 6,
                               nil.expand(size, q, c)], -1)
        own = own_of(b["qv"], b["qx"])[:, :, None, :].expand(-1, -1, c, -1)
        told = torch.cat([owned[0], strength[0], owned[1], strength[1], gathered[0], gathered[1], self.cand(cand),
                          own, numbers], -1)
        return self.score(told)[..., 0].masked_fill(~have, -1e4)


def tensors(arrays: dict, device: str) -> dict:
    return {key: torch.from_numpy(value).to(device, non_blocking=True) for key, value in arrays.items()}


def loaded(path: str, device: str) -> Net:
    held = torch.load(path, map_location=device, weights_only=True)
    net = Net(held["width"]).to(device)
    net.load_state_dict(held["state"])
    return net.eval()
