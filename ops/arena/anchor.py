"""Hidden anchor for the cross-arena (retired; its document is in the private archive).

Tasks are generated from a seed only the Lab process knows.

Phase 0 seed: HMAC-SHA256(ECOOORG_DATA_TOKEN, "arena-anchor-v1"). Replace by a dedicated ARENA_ANCHOR_SEED later.
Reverse task family: a synthetic attempt archive with hidden per-pair success rates; the twin's outcome predictor is
scored walk-forward (Brier of p_validated and MAE of expected_fitness against the plain running baseline).
"""

from __future__ import annotations

import hashlib
import hmac
import random

ANCHOR_VERSION = "anchor-v1"
DEV_SEED = b"arena-dev-public-seed"


def derive_seed(secret: str) -> bytes:
    return hmac.new(secret.encode("utf-8"), b"arena-anchor-v1", hashlib.sha256).digest()


def _rng(seed: bytes, *parts: object) -> random.Random:
    digest = hmac.new(seed, "|".join(str(p) for p in parts).encode("utf-8"), hashlib.sha256).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def reverse_task(seed: bytes, stream: str, round_id: int, index: int) -> dict:
    """One synthetic archive: targets and metrics with hidden success rates, attempts drawn in time order."""
    rng = _rng(seed, ANCHOR_VERSION, "reverse", stream, round_id, index)
    targets = [f"t{n}" for n in range(rng.randint(4, 8))]
    metrics = [f"m{n}" for n in range(rng.randint(2, 3))]
    target_rate = {t: rng.betavariate(2, 4) for t in targets}
    rate = {(t, m): min(0.95, max(0.02, target_rate[t] + rng.uniform(-0.15, 0.15))) for t in targets for m in metrics}
    history = []
    for n in range(rng.randint(70, 130)):
        target, metric = rng.choice(targets), rng.choice(metrics)
        ok = rng.random() < rate[(target, metric)]
        fitness = min(1.0, max(0.0, (0.45 if ok else 0.12) + 0.3 * rate[(target, metric)] + rng.gauss(0, 0.05)))
        history.append(
            {
                "attempt_count": n,
                "status": "test_validated" if ok else "failed",
                "features": {
                    "target": target,
                    "metric_id": metric,
                    "fitness": round(fitness, 4),
                    "ops": "e4_produced" if ok and rng.random() < 0.3 else None,
                },
            }
        )
    return {"family": "reverse_predictor", "history": history}


def reverse_tasks(seed: bytes, stream: str, round_id: int, count: int) -> list[dict]:
    return [reverse_task(seed, stream, round_id, i) for i in range(count)]


def genesis_task(seed: bytes, stream: str, round_id: int, index: int) -> dict:
    """One synthetic population for parent selection. Observable: noisy quality and a behavior descriptor.
    Hidden: the true value of each candidate as a parent = true quality + w * true novelty (kNN distance, k = 5)."""
    rng = _rng(seed, ANCHOR_VERSION, "genesis", stream, round_id, index)
    size = rng.randint(24, 48)
    weight = rng.uniform(0.2, 0.4)
    noise = rng.uniform(0.05, 0.12)
    desc = [(rng.random(), rng.random()) for _ in range(size)]
    truth = [rng.betavariate(2, 3) for _ in range(size)]
    novelty = []
    for i, d in enumerate(desc):
        dist = sorted(((d[0] - e[0]) ** 2 + (d[1] - e[1]) ** 2) ** 0.5 for j, e in enumerate(desc) if j != i)[:5]
        novelty.append(sum(dist) / len(dist))
    value = [t + weight * n for t, n in zip(truth, novelty, strict=True)]
    quality = [min(1.0, max(0.0, t + rng.gauss(0, noise))) for t in truth]
    population = [
        {"i": i, "quality": round(quality[i], 5), "descriptor": [round(desc[i][0], 5), round(desc[i][1], 5)]}
        for i in range(size)
    ]
    return {"family": "genesis_selector", "population": population, "hidden_value": [round(v, 6) for v in value]}


def genesis_tasks(seed: bytes, stream: str, round_id: int, count: int) -> list[dict]:
    return [genesis_task(seed, stream, round_id, i) for i in range(count)]
