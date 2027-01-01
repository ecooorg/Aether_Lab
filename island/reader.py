"""What the reader (`reader_model.py`) says of a remembered world, worked out with numpy alone.

    held = Held(weights, context)     # context: (act, flat inputs, description), oldest first, each act once
    held.shares("strike", [flat])     # which effects this act has, and the share of each and of "something else"

The weights are a file made by `packed_weights` from a trained network. Written by the assistant (outside work).
"""

from functools import cache

import numpy as np

from .second import effects_of, quiet


@cache
def weights_of(path: str) -> dict:
    with np.load(path) as held:
        return {key: held[key].astype(np.float32) if held[key].ndim else held[key].item() for key in held.files}


def packed_weights(source: str, out: str) -> None:
    """A trained network (a file of torch) as half-precision numbers."""
    import torch

    held = torch.load(source, map_location="cpu", weights_only=True)
    np.savez_compressed(out, width=held["width"], turns=held["turns"],
                        **{key: value.numpy().astype(np.float16) for key, value in held["state"].items()})


def gelu(x):
    """The exact one, with the error function by Abramowitz and Stegun 7.1.26 (off by less than 2e-7)."""
    z = np.abs(x) * 0.7071067811865476
    t = 1 / (1 + 0.3275911 * z)
    erf = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(
        -z * z)
    return x * 0.5 * (1 + np.copysign(erf, x))


def softmax(x, axis):
    e = np.exp(x - x.max(axis, keepdims=True))
    return e / e.sum(axis, keepdims=True)


def taken(states, index):
    return states[np.maximum(index, 0)] * (index >= 0)[..., None]


class Held:
    """A world as read: states of its values, acts, effects and observations."""

    def __init__(self, weights: dict, context: list):
        self.w, self.width, self.turns = weights, weights["width"], weights["turns"]
        self.heads = weights["alike.weight"].shape[0]
        self.acts = {verb: n for n, verb in enumerate(dict.fromkeys(verb for verb, *_ in context))}
        two = np.zeros(len(self.acts), np.float32)
        self.values: dict = {}
        kinds = [0, 1, 2]  # the first three nodes stand for a value of each feature never met
        k = len(context)
        self.x = np.full((k, 6), -1)
        raw = np.full((k, 6), -1)
        act, quiets = np.zeros(k, int), np.zeros(k, np.float32)
        for n, (verb, flat, told) in enumerate(context):
            act[n], quiets[n], two[self.acts[verb]] = self.acts[verb], quiet(told), len(flat) == 6
            for place, value in enumerate(flat):
                key = place % 3, value
                if key not in self.values:
                    self.values[key] = len(kinds)
                    kinds.append(place % 3)
                self.x[n, place], raw[n, place] = self.values[key], value
        effect = act.copy()  # the first effects are "nothing", one for each act
        self.effects = [(verb, None) for verb in self.acts]
        told_, fixed = [], []
        for _ in self.acts:
            line = np.zeros(21, np.float32)
            line[2:8], line[20] = 1, 1
            told_.append(line)
            fixed.append([-1] * 6)
        for verb, number in self.acts.items():
            mine = [n for n in range(k) if act[n] == number]
            found, labels = effects_of([context[n][1:] for n in mine])
            for n, label in zip(mine, labels, strict=True):
                effect[n] = len(self.effects) + label - 1 if label else number
            for description in found:
                line, given = np.zeros(21, np.float32), [-1] * 6
                for slot in (0, 1):
                    ways_of = description[slot] if slot < len(description) else ()
                    if ways_of is None:
                        line[slot] = 1
                        continue
                    for f in range(3):
                        ways, place = ways_of[f] if ways_of else {"same"}, 3 * slot + f
                        line[2 + place], line[8 + place] = "same" in ways, "other" in ways
                        value = next((way for way in ways if isinstance(way, int)), None)
                        if value is not None:
                            line[14 + place] = 1
                            key = f, value
                            if key not in self.values:
                                self.values[key] = len(kinds)
                                kinds.append(f)
                            given[place] = self.values[key]
                self.effects.append((verb, description))
                told_.append(line)
                fixed.append(given)
        self.told_bits, self.fixed = np.array(told_), np.array(fixed)
        self.eact = np.array([self.acts[verb] for verb, _ in self.effects])
        self.act, self.two = act, two
        both = ((raw[:, :3] == raw[:, 3:]) & (raw[:, 3:] >= 0)).astype(np.float32)
        age = (np.log1p(np.arange(k - 1, -1, -1)) / 6).astype(np.float32)
        self._read(np.array(kinds), act, effect, np.column_stack([both, age, quiets]))

    # -- layers ---------------------------------------------------------------------------------------------------
    def line(self, name, x):
        out = x @ self.w[name + ".weight"].T
        bias = self.w.get(name + ".bias")
        return out if bias is None else out + bias

    def mlp(self, name, x):
        return self.line(name + ".2", gelu(self.line(name + ".0", x)))

    def norm(self, name, x):
        centred = x - x.mean(-1, keepdims=True)
        return centred / np.sqrt((centred**2).mean(-1, keepdims=True) + 1e-5) * self.w[name + ".weight"] + self.w[
            name + ".bias"]

    def placed(self, kind, turn, parts):
        return sum(parts[:, place] @ self.w[f"{kind}.{turn}.{place}.weight"].T for place in range(6))

    def pool(self, name, states, seen, index):
        k, places = index.shape
        nodes, heads, width = len(states), self.heads, self.width
        at = index.reshape(-1)
        keep = at >= 0
        value = self.line(name + ".value", seen).reshape(k * places, heads, -1)[keep]
        weight = np.exp(np.clip(self.line(name + ".strength", seen), -6, 6)).reshape(k * places, heads)[keep]
        total, summed = np.zeros((nodes, heads), np.float32), np.zeros((nodes, heads, width // heads), np.float32)
        np.add.at(total, at[keep], weight)
        np.add.at(summed, at[keep], value * weight[..., None])
        mean = (summed / (total[..., None] + 1e-4)).reshape(nodes, width)
        return self.norm(name + ".norm",
                         states + self.mlp(name + ".update", np.concatenate([states, mean, np.log1p(total)], -1)))

    def _read(self, kinds, act, effect, start):
        values = self.w["feature.weight"][kinds]
        acts = self.line("act", self.two[:, None])
        effects = self.mlp("effect", self.told_bits) + acts[self.eact]
        seen = self.line("start", start.astype(np.float32))
        for turn in range(self.turns):
            placed = self.placed("placed", turn, taken(values, self.x))
            news = np.concatenate([seen, placed, acts[act], effects[effect]], -1)
            seen = self.norm(f"seen_norm.{turn}", seen + self.mlp(f"seen.{turn}", news))
            values = self.pool(f"to_values.{turn}", values, seen, self.x)
            acts = self.pool(f"to_acts.{turn}", acts, seen, act[:, None])
            effects = self.pool(f"to_effects.{turn}", effects, seen, effect[:, None])
            fixed = self.placed("fixed", turn, taken(values, self.fixed))
            effects = effects + self.mlp(f"tell.{turn}", np.concatenate([effects, fixed, acts[self.eact]], -1))
        self.states = values, acts, effects
        heads = self.heads
        self.key = self.line("key", seen).reshape(len(seen), heads, -1)
        self.have = self.line("have", seen).reshape(len(seen), heads, -1)

    # -- questions ------------------------------------------------------------------------------------------------
    def shares(self, verb: str, flats: list) -> tuple[list, np.ndarray]:
        """(numbers of this act's effects, (questions, effects + 1) shares; the last: something not seen so far)."""
        number, q = self.acts[verb], len(flats)
        raw = np.full((q, 6), -1)
        raw[:, : len(flats[0])] = flats
        x = np.array([[self.values.get((place % 3, value), place % 3) if value >= 0 else -1
                       for place, value in enumerate(line)] for line in raw.tolist()])
        values, acts, effects = self.states
        both = ((raw[:, :3] == raw[:, 3:]) & (raw[:, 3:] >= 0)).astype(np.float32)
        act = np.repeat(acts[number][None], q, 0)
        state = self.mlp("question", np.concatenate(
            [self.placed("placed", self.turns, taken(values, x)), act, both, np.full((q, 1), self.two[number])], -1))
        same_act = np.broadcast_to((self.act == number).astype(np.float32), (q, len(self.act)))
        same = ((x[:, None] == self.x[None]) & (x[:, None] >= 0)).astype(np.float32)
        like = self.line("alike", np.concatenate(
            [same_act[..., None], same, same.sum(-1, keepdims=True) * same_act[..., None]], -1))
        ask = self.line("ask", state).reshape(q, self.heads, -1)
        weight = softmax(np.einsum("qhd,khd->qkh", ask, self.key) / ask.shape[-1] ** 0.5 + like, 1)
        read = np.einsum("qkh,khd->qhd", weight, self.have).reshape(q, -1)
        state = state + self.mlp("after", np.concatenate([state, read], -1))
        mine = [n for n, (own, _) in enumerate(self.effects) if own == verb]
        options = np.repeat(effects[mine][None], q, 0)
        wide = np.repeat(state[:, None], len(mine), 1)
        logits = self.mlp("score", np.concatenate([wide, options, wide * options], -1))[..., 0]
        logits = np.where(self._possible(x, mine), logits, -1e4)
        unseen = self.mlp("unseen", np.concatenate([state, act], -1))
        return mine, softmax(np.concatenate([logits, unseen], -1), -1)

    def _possible(self, x, mine):
        told, fixed = self.told_bits[mine][None], self.fixed[mine][None]
        swapped, x = np.concatenate([x[:, 3:], x[:, :3]], -1)[:, None], x[:, None]
        other = told[..., 8:14] > 0
        kept = (told[..., 2:8] > 0) | (other & (swapped == x)) | (~other & (fixed == x)) | (x < 0)
        return (told[..., 20] > 0) | (told[..., :2].sum(-1) > 0) | ~kept.all(-1)
