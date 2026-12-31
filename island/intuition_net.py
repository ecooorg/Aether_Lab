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

import torch
from torch import nn

from . import intuition, intuition_worlds
from .intuition_model import C, K, Net, loaded, packed, tensors
from .physics import VERBS

Q = 24  # questions of one training example
MIZAR = "ideas.barren+hard+hindsight+hunger+kin+letter+out+rested+stirred"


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
    start, step = time.monotonic(), 0
    for batch in loader:
        done = (time.monotonic() - start) / (60 * args.minutes)
        if done >= 1 or (args.steps and step >= args.steps):
            break
        warm = min(1.0, (step + 1) / 500)
        for group in optimiser.param_groups:
            group["lr"] = args.rate * warm * 0.5 * (1 + math.cos(math.pi * max(done, 0)))
        b = tensors({k: v.numpy() if torch.is_tensor(v) else v for k, v in batch.items()}, device)
        loss, *_ = scored(net, b)  # full precision: the gathered weights overflow half precision
        optimiser.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        optimiser.step()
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
