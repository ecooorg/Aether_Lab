"""Switch `intuit`: what an act never tried will do, told by the intuition network (step 1.12).

The network (`intuition_model.py`) reads every distinct act the agent remembers, of all verbs together, and gives each
effect of the verb seen so far its share. The agent takes the largest one and its share as its sureness; everything
else stays. An act it remembers is told from memory, and a verb it never tried stays unknown, as before.

The weights are private and are named by the environment variable `AETHER_INTUITION_NET`; numpy and torch are needed
only where the switch is on. Stop rule: Aether, docs/IDEAS.md section 9.
"""

import os
from functools import cache

from .intuition import asked
from .physics import VERBS
from .second import effects_of

PATH = "AETHER_INTUITION_NET"


@cache
def network(path: str):
    import torch

    from .intuition_model import loaded

    torch.set_num_threads(1)  # many lives run side by side, one on each core
    return loaded(path, "cpu")


def required() -> str:
    path = os.environ.get(PATH)
    if not path:
        raise ValueError(f"the switch intuit needs the weights named by {PATH}")
    return path


def prepared(context: list) -> tuple:
    """(effects of every verb, the arrays of one question over this context) from (verb, inputs, description)."""
    from .intuition_model import C, K, packed

    context = context[-K:]
    example = asked(context, [])
    effects = {verb: effects_of([item[1:] for item in context if item[0] == verb])[0] for verb in VERBS}
    c = max(C, *(len(candidates) for candidates in example["candidates"]))
    return effects, packed([example], max(len(context), 1), c, 1)


def shares(held: tuple, verb: str, flat: tuple) -> tuple[list, list]:
    """(effects of this verb, the share of 'nothing' and of each of them) for these inputs."""
    import torch

    effects, arrays = held
    arrays["qv"][0, 0], arrays["there"][0, 0] = VERBS.index(verb), True
    arrays["qx"][0, 0] = -1
    arrays["qx"][0, 0, : len(flat)] = flat
    net = network(required())
    with torch.inference_mode():
        told = net({key: torch.from_numpy(value) for key, value in arrays.items()}).softmax(-1)[0, 0]
    return effects[verb], told[: len(effects[verb]) + 1].tolist()
