def zigzag_l0(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 1; 0 for an empty list."""
    up = 0
    down = 0
    last = None
    for x in values:
        if last is not None and x > last:
            up = down + 1
        elif last is not None and x < last:
            down = up + 1
        elif last is None:
            up = 1
            down = 1
        last = x
    return max(up, down) if values else 0
