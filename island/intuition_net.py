"""The intuition network (step 1.12). Needs numpy and torch, so no agent and no test imports it.

    python -m island.intuition_net train --minutes 90 --width 64 --out net64.pt
    python -m island.intuition_net judge --net net64.pt --seeds 4333-4348

`judge` compares it with the regression of the agent on one life of Mizar per island, as the stop rule in Aether,
docs/IDEAS.md section 9, says: mean surprise and share of right forecasts over the cuts at a quarter, half and three
quarters of the distinct acts. The islands 4301 to 4332 are looked at once, by the network that was already chosen.
"""

import argparse
import math
import multiprocessing
import random
import time

import numpy as np
import torch
from torch import nn

from . import intuition, intuition_worlds
from .physics import VERBS

K, C, Q = 224, 10, 24  # observations, candidates of a verb and questions of one training example
MIZAR = "ideas.barren+hard+hindsight+hunger+kin+letter+out+rested+stirred"
NATURAL = {1: 4, 2: 5}  # feature -> number of its natural values


def packed(examples: list, k: int, c: int, q: int) -> dict[str, np.ndarray]:
    size = len(examples)
    out = {
        "cv": np.zeros((size, k), np.int64), "cx": np.full((size, k, 6), -1, np.int64),
        "cl": np.full((size, k), -1, np.int64), "cd": np.zeros((size, k, intuition.WIDTH), np.float32),
        "cn": np.zeros((size, k), np.int64), "cand": np.zeros((size, 4, c, intuition.WIDTH), np.float32),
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
PAIR = OWN + OWN + intuition.WIDTH + 12 + 4 + 3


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
        self.cand = mlp(intuition.WIDTH, width, width)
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
            start = slot * intuition.SLOT + 2 + 2 * (2 + intuition.VALUES) + 2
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
        cand = b["cand"].gather(1, verb.expand(-1, -1, c, intuition.WIDTH))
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


def scored(net: Net, b: dict) -> tuple[torch.Tensor, int, int, float]:
    """(loss, questions asked, right ones, sum of surprise over them); an effect not yet seen counts as 0.01."""
    logits = net(b)
    known = b["ql"] >= 0
    share = logits.softmax(-1)
    told = share.gather(2, b["ql"].clamp(0)[..., None])[..., 0]
    loss = nn.functional.cross_entropy(logits[known], b["ql"][known])
    right = int(((told >= share.max(-1).values - 1e-6) & known).sum())
    surprise = -torch.log(torch.where(known, told, torch.zeros_like(told)).clamp(min=0.01))
    return loss, int(b["there"].sum()), right, float(surprise[b["there"]].sum().detach())


class Worlds(torch.utils.data.IterableDataset):
    def __init__(self, batch: int, stream: int):
        self.batch, self.stream = batch, stream

    def __iter__(self):
        worker = torch.utils.data.get_worker_info()
        rng = random.Random(f"intuition {self.stream} {worker.id if worker else 0}")
        while True:
            yield packed([intuition_worlds.episode(rng, Q) for _ in range(self.batch)], K, C, Q)


def train(args) -> None:
    device = f"cuda:{args.gpu}" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(args.width)
    net = Net(args.width).to(device)
    print(f"# {sum(p.numel() for p in net.parameters())} weights on {device}", flush=True)
    rng = random.Random("intuition validation")
    checked = [packed([intuition_worlds.episode(rng, Q) for _ in range(args.batch)], K, C, Q) for _ in range(12)]
    loader = torch.utils.data.DataLoader(Worlds(args.batch, args.width), batch_size=None, num_workers=args.loaders,
                                         prefetch_factor=4 if args.loaders else None)
    optimiser = torch.optim.AdamW(net.parameters(), lr=args.rate, weight_decay=0.01)
    scaler = torch.amp.GradScaler(enabled=device != "cpu")
    start, step = time.monotonic(), 0
    for batch in loader:
        done = (time.monotonic() - start) / (60 * args.minutes)
        if done >= 1 or (args.steps and step >= args.steps):
            break
        warm = min(1.0, (step + 1) / 500)
        for group in optimiser.param_groups:
            group["lr"] = args.rate * warm * 0.5 * (1 + math.cos(math.pi * max(done, 0)))
        b = tensors({k: v.numpy() if torch.is_tensor(v) else v for k, v in batch.items()}, device)
        with torch.autocast("cuda" if device != "cpu" else "cpu", enabled=device != "cpu"):
            loss, *_ = scored(net, b)
        optimiser.zero_grad()
        scaler.scale(loss).backward()
        scaler.unscale_(optimiser)
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        scaler.step(optimiser)
        scaler.update()
        step += 1
        if step % args.every == 0 or step == args.steps:
            with torch.no_grad():
                counts = [scored(net, tensors(arrays, device)) for arrays in checked]
            asked = sum(c[1] for c in counts)
            print(f"# step {step} at {done:.2f}: loss {loss.item():.3f}; held worlds: loss "
                  f"{sum(float(c[0]) for c in counts) / len(counts):.3f} right "
                  f"{sum(c[2] for c in counts) / asked:.3f} surprise {sum(c[3] for c in counts) / asked:.3f}",
                  flush=True)
            torch.save({"width": args.width, "state": net.state_dict(), "step": step}, args.out)
    torch.save({"width": args.width, "state": net.state_dict(), "step": step}, args.out)
    print(f"# done: {step} steps, {(time.monotonic() - start) / 60:.0f} minutes", flush=True)


def lived(job: tuple) -> list:
    """The distinct acts of one life of the learner on an island."""
    from . import world
    from .run import raised_by

    seed, change, learner = job
    island, agent, log = world.Island(seed, change), raised_by(learner)(seed), []
    note = agent.note

    def keep(verb, old, new):
        log.append((verb, old, new))
        note(verb, old, new)

    agent.note = keep
    senses = island.senses()
    for _ in range(world.WEEK * world.DAY):
        senses = island.step(agent.act(senses))
    return intuition.distinct(log)


def regression(context: list, queries: list) -> tuple[float, int]:
    """(sum of surprise, right ones) of the regression the agent uses, fitted verb by verb on the context."""
    from .ideas import HARD
    from .third import fit, keys_of, weighed

    total, right, fitted = 0.0, 0, {}
    for verb, flat, seen in queries:
        if verb not in fitted:
            samples = [item[1:] for item in context if item[0] == verb]
            fitted[verb] = fit(samples, HARD[verb]) if samples else ([], {})
        effects, weights = fitted[verb]
        share = weighed(weights, keys_of(flat, HARD[verb]), len(effects) + 1) if effects else [1.0]
        label = intuition.label_of(effects, seen)
        total -= math.log(0.01 if label is None else max(share[label], 0.01))
        right += label is not None and share[label] == max(share)
    return total, right


def network(net: Net, context: list, queries: list, device: str) -> tuple[float, int]:
    example = intuition.asked(context, queries)
    c = max(C, *(len(candidates) for candidates in example["candidates"]))
    total, right = 0.0, 0
    for first in range(0, len(queries), Q):
        part = {**example, "queries": example["queries"][first : first + Q]}
        arrays = packed([part], max(len(context), 1), c, len(part["queries"]))
        for j, (_, _, label) in enumerate(part["queries"]):  # `packed` hides labels beyond its width; none here
            arrays["ql"][0, j] = -1 if label is None else label
        b = tensors(arrays, device)
        with torch.no_grad():
            share = net(b).softmax(-1)[0]
        for j, (_, _, label) in enumerate(part["queries"]):
            told = 0.0 if label is None else float(share[j, label])
            total -= math.log(max(told, 0.01))
            right += label is not None and told >= float(share[j].max()) - 1e-6
    return total, right


def loaded(path: str, device: str) -> Net:
    held = torch.load(path, map_location=device, weights_only=True)
    net = Net(held["width"]).to(device)
    net.load_state_dict(held["state"])
    return net.eval()


def judge(args) -> None:
    from .trial import numbers

    device = "cuda" if torch.cuda.is_available() else "cpu"
    nets = {path: loaded(path, device) for path in args.net}
    change = None if args.change == "none" else args.change
    seeds = numbers(args.seeds)
    with multiprocessing.get_context("spawn").Pool() as pool:
        logs = pool.map(lived, [(seed, change, args.learner) for seed in seeds], chunksize=1)
    sums = {name: [0.0, 0] for name in ("regression", *nets)}
    count = 0
    for items in logs:
        for part in (0.25, 0.5, 0.75):
            cut = int(len(items) * part)
            if cut < 4 or len(items) - cut < 2:
                continue
            context, queries = items[:cut], items[cut:]
            count += len(queries)
            told = {"regression": regression(context, queries)}
            told |= {name: network(net, context, queries, device) for name, net in nets.items()}
            for name, (total, right) in told.items():
                sums[name][0] += total
                sums[name][1] += right
    print(f"# {len(logs)} islands {args.seeds}, change {args.change}, {count} forecasts, learner {args.learner}")
    base = sums["regression"][0] / count
    for name, (total, right) in sums.items():
        print(f"{name}: surprise {total / count:.3f} ({total / count / base:.2f} of the regression's), "
              f"right {right / count:.3f}", flush=True)
    shares = {verb: sum(item[0] == verb for items in logs for item in items) for verb in VERBS}
    print(f"# distinct acts by verb: {shares}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("do", choices=("train", "judge"))
    parser.add_argument("--width", type=int, default=64)
    parser.add_argument("--minutes", type=float, default=60)
    parser.add_argument("--steps", type=int, default=0)
    parser.add_argument("--every", type=int, default=500)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--rate", type=float, default=1e-3)
    parser.add_argument("--loaders", type=int, default=2)
    parser.add_argument("--gpu", type=int, default=0)
    parser.add_argument("--out", default="net.pt")
    parser.add_argument("--net", nargs="+")
    parser.add_argument("--seeds", default="4333-4348")
    parser.add_argument("--change", default="none")
    parser.add_argument("--learner", default=MIZAR)
    args = parser.parse_args()
    train(args) if args.do == "train" else judge(args)


if __name__ == "__main__":
    main()
