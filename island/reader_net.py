"""The reader's training (`reader_model.py`) on made-up worlds (`reader_worlds.py`). Needs torch.

    python -m island.reader_net --minutes 280 --width 128 --out reader128.pt

Worlds held back from the same makers show how it goes: surprise (mean of -log of the share given to what happened, an
effect not yet seen here counting by the answer "something else") and the share of right answers.
"""

import argparse
import math
import time

import torch
from torch import nn

from .reader_model import EFFECTS, NODES, OFFSET, Reader
from .reader_worlds import ACTS, lived, mixed

STEPS, QUESTIONS = 400, 32


def nodes_of(x: torch.Tensor) -> torch.Tensor:
    return torch.where(x >= 0, x + torch.tensor(OFFSET * 2, device=x.device), -1)


def laid_out(log: dict, two: torch.Tensor, cut: torch.Tensor, questions: int = QUESTIONS, pick=None) -> dict:
    """The first `cut` acts of each life as what was seen, and questions from the acts after them (those at `pick`)."""
    size, k, g = *log["act"].shape, log["act"].device
    place = torch.arange(k, device=g)
    early = place < cut[:, None]
    flat = log["act"] + ACTS * ((log["x"] + 1) * 23 ** torch.arange(6, device=g)).sum(-1)
    equal = flat[:, :, None] == flat[:, None]
    later = (equal & early[:, None] & (place[None, None] > place[None, :, None])).any(2)
    valid = early & ~later  # of an act done twice only the last is remembered
    known = (equal & early[:, None]).any(2)
    if pick is None:
        may = (~early & ~known).float()
        may = torch.where(may.sum(1, keepdim=True) > 0, may, (~early).float())
        pick = torch.multinomial(may, questions, replacement=True)
    # effects by the order in which they are first met; the first ACTS are "nothing" for each act
    effect = log["effect"]
    alike = (effect[:, :, None] == effect[:, None]) & (effect >= 0)[:, :, None]
    first = (alike & valid[:, None]).long().argmax(2)
    has = (alike & valid[:, None]).any(2)
    heads = has & (first == place) & valid
    number = heads.long().cumsum(1) - 1 + ACTS
    label = torch.where(has, number.gather(1, first), EFFECTS)
    label = torch.where(label >= EFFECTS, EFFECTS, label)
    label = torch.where(effect < 0, log["act"], label)
    x, y = log["x"], log["y"]
    swapped = torch.cat([x[..., 3:], x[..., :3]], -1)
    member = torch.where(valid & (label < EFFECTS), label, EFFECTS)
    at = member[..., None].expand(-1, -1, 6)

    def all_of(what):  # does it hold for every observation of the effect?
        out = torch.ones(size, EFFECTS + 1, 6, dtype=torch.long, device=g)
        return out.scatter_reduce(1, at, what.long(), "amin")[:, :EFFECTS]

    low = torch.full((size, EFFECTS + 1, 6), 99, device=g).scatter_reduce(1, at, y, "amin")[:, :EFFECTS]
    high = torch.full((size, EFFECTS + 1, 6), -9, device=g).scatter_reduce(1, at, y, "amax")[:, :EFFECTS]
    there = torch.zeros(size, EFFECTS + 1, device=g).scatter_add(1, member, valid.float())[:, :EFFECTS] > 0
    eact = torch.zeros(size, EFFECTS + 1, dtype=torch.long, device=g).scatter(1, member, log["act"])[:, :EFFECTS]
    nothing = torch.arange(EFFECTS, device=g) < ACTS
    eact = torch.where(nothing, torch.arange(EFFECTS, device=g), eact)
    there = there | nothing
    absent = all_of(x < 0)
    gone = all_of(y < 0) * (1 - absent)
    same, other = all_of(y == x) * (1 - gone), all_of((y == swapped) & (swapped >= 0)) * (1 - gone) * (1 - absent)
    other = other * ~nothing[:, None]
    same = torch.where(nothing[:, None], torch.ones_like(same), same)
    fixed = all_of(y != x).bool() & (low == high) & (gone == 0) & (absent == 0) & there[..., None] & ~nothing[:, None]
    told = torch.cat([gone[..., (0, 3)] * there[..., None], same * there[..., None], other * there[..., None],
                      fixed.long(), nothing[None, :, None].expand(size, -1, 1)], -1).float()
    x = nodes_of(x)
    both = (x[..., :3] == x[..., 3:]) & (x[..., 3:] >= 0)
    qact = log["act"].gather(1, pick)
    count = valid.long().sum(1, keepdim=True)
    kind = torch.bucketize(torch.arange(NODES, device=g), torch.tensor(OFFSET[1:], device=g), right=True)
    out = {
        "act": log["act"], "x": x, "effect": torch.where(label < EFFECTS, label, -1),
        "valid": valid & (label < EFFECTS),
        "both": both.float(), "age": torch.log1p((count - valid.long().cumsum(1)).clamp(min=0).float()) / 6,
        "quiet": (effect < 0).float(), "two": two, "kind": kind.expand(size, -1), "eact": eact, "there": there,
        "told": told, "fixed": torch.where(fixed, nodes_of(low), -1), "nothing": nothing.expand(size, -1),
        "qact": qact, "qx": x.gather(1, pick[..., None].expand(-1, -1, 6)),
        "qboth": both.gather(1, pick[..., None].expand(-1, -1, 3)).float(), "qtwo": two.gather(1, qact).float(),
        "qy": nodes_of(y.gather(1, pick[..., None].expand(-1, -1, 6))),
    }
    return out | {"label": right(out)}


def right(b: dict) -> torch.Tensor:
    """The effect that makes of the things of each question what came of them; EFFECTS when none seen so far does."""
    x = b["qx"][:, :, None]
    swapped = torch.cat([x[..., 3:], x[..., :3]], -1)
    told = b["told"][:, None]
    gone = told[..., :2].repeat_interleave(3, -1) > 0
    made = torch.where(told[..., 2:8] > 0, x, torch.where(told[..., 8:14] > 0, swapped, b["fixed"][:, None]))
    made = torch.where(gone | (x < 0), -1, made)
    fits = (made == b["qy"][:, :, None]).all(-1) & Reader.possible(b)
    return torch.where(fits.any(-1), fits.long().argmax(-1), EFFECTS)


def cuts(size: int, g) -> torch.Tensor:
    """More often early than late: a young agent asks too."""
    low, high = math.log(5), math.log(STEPS - 20)
    return torch.exp(low + (high - low) * torch.rand(size, device=g) ** 0.8).long()


def part(log: dict, rows: torch.Tensor) -> dict:
    return {key: value[rows] for key, value in log.items()}


def worlds(size: int, g, first: float, skew: float = 0.0, grown: float = 0.0) -> dict:
    with torch.no_grad():
        w = mixed(size, g, first, skew, grown)
        return lived(w, STEPS) | {"two": w["two"]}


def asked(pool: dict, rows: torch.Tensor) -> dict:
    some = part(pool, rows)
    return laid_out(some, some["two"], cuts(len(rows), rows.device))


def told(net: nn.Module, b: dict) -> tuple:
    logits = net(b)
    loss = nn.functional.cross_entropy(logits.flatten(0, 1), b["label"].flatten())
    return loss, (logits.argmax(-1) == b["label"]).float().mean()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, default=128)
    parser.add_argument("--turns", type=int, default=4)
    parser.add_argument("--minutes", type=float, default=60)
    parser.add_argument("--steps", type=int, default=0)
    parser.add_argument("--every", type=int, default=1000)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--worlds", type=int, default=768)
    parser.add_argument("--reuse", type=int, default=5)
    parser.add_argument("--rate", type=float, default=1e-3)
    parser.add_argument("--first", type=float, default=0.3, help="share of worlds of the first island")
    parser.add_argument("--mean", type=float, default=0.999, help="how slowly the kept weights follow the trained ones")
    parser.add_argument("--skew", type=float, default=0.0, help="share of drawn worlds whose seasons differ in kind")
    parser.add_argument("--grown", type=float, default=0.0, help="share of first islands with more materials")
    parser.add_argument("--begin", help="weights to go on from; their width and turns hold")
    parser.add_argument("--gpu", type=int, default=0)
    parser.add_argument("--out", default="reader.pt")
    args = parser.parse_args()
    g = torch.device(f"cuda:{args.gpu}" if torch.cuda.is_available() else "cpu")
    before = torch.load(args.begin, map_location=g, weights_only=True) if args.begin else None
    if before:
        args.width, args.turns = before["width"], before["turns"]
    torch.manual_seed(1000 + args.width + (before["step"] if before else 0))
    held = {"first": worlds(256, g, 0.999), "any": worlds(256, g, 0.004), "seasons": worlds(256, g, 0.004, 1.0),
            "grown": worlds(256, g, 0.004, 0.0, 0.992)}
    checked = {name: [asked(pool, torch.arange(k, k + 64, device=g)) for k in range(0, 256, 64)]
               for name, pool in held.items()}
    net = Reader(args.width, turns=args.turns).to(g)
    if before:
        net.load_state_dict(before["state"])
    print(f"# {sum(p.numel() for p in net.parameters())} weights on {g}", flush=True)
    optimiser = torch.optim.AdamW(net.parameters(), lr=args.rate, weight_decay=0.01, betas=(0.9, 0.98))
    mean = torch.optim.swa_utils.AveragedModel(net, multi_avg_fn=torch.optim.swa_utils.get_ema_multi_avg_fn(args.mean))
    start, step, pool, left = time.monotonic(), 0, None, 0

    def save() -> None:
        torch.save({"width": args.width, "turns": args.turns, "state": mean.module.state_dict(), "step": step},
                   args.out)

    while True:
        done = (time.monotonic() - start) / (60 * args.minutes)
        if args.steps:
            done = max(done, step / args.steps)
        if done >= 1:
            break
        if left == 0:
            pool = worlds(args.worlds, g, args.first, args.skew, args.grown)
            left = args.reuse * args.worlds // args.batch
        left -= 1
        for group in optimiser.param_groups:
            warm = min(1.0, (step + 1) / (100 if before else 1000))
            group["lr"] = args.rate * warm * (0.02 + 0.98 * 0.5 * (1 + math.cos(math.pi * done)))
        loss, _ = told(net, asked(pool, torch.randint(args.worlds, (args.batch,), device=g)))
        optimiser.zero_grad(set_to_none=True)
        loss.backward()
        size = nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        if torch.isfinite(size):
            optimiser.step()
            mean.update_parameters(net)
        step += 1
        if step % args.every == 0:
            with torch.no_grad():
                lines = {name: [told(mean.module, b) for b in batches] for name, batches in checked.items()}
            says = "; ".join(f"{name}: surprise {sum(float(a) for a, _ in told_) / len(told_):.3f} right "
                             f"{sum(float(c) for _, c in told_) / len(told_):.3f}" for name, told_ in lines.items())
            print(f"# step {step} at {done:.3f}: {says}", flush=True)
            save()
    save()
    print(f"# done: {step} steps, {(time.monotonic() - start) / 60:.0f} minutes", flush=True)


if __name__ == "__main__":
    main()
