"""The control islands: lived on every night to show the Owner how the agent moves (days.py). They are only shown.
Nothing is chosen or learned from lives on them, so an agent made later has no advantage over an earlier one."""

SEEDS = "62001-62040"
_first, _last = (int(n) for n in SEEDS.split("-"))


def closed(lives: list[dict]) -> list[dict]:
    """The lives, refused as a whole when any was lived on a control island: for whatever chooses or learns."""
    if any(_first <= r.get("seed", 0) <= _last for r in lives):
        raise ValueError(f"lives on the control islands {SEEDS} are only shown; nothing is chosen or learned from them")
    return lives
