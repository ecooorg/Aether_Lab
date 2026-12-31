"""Changes of the agent's code written by a language model (`proposer.py`). One file, one change: `class Change`, a
mixin put before `Ideas`. A file is added only after `proposer.check` passes, and runs only in jobs without secrets."""

import importlib


def load(name: str) -> type:
    if not (name.isascii() and name.isalnum()):
        raise ValueError(f"not the name of a change: {name!r}")
    return importlib.import_module(f"{__name__}.{name}").Change
