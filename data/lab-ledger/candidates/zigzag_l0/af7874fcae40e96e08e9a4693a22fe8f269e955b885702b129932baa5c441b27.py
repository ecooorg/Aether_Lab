def zigzag_l0(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 1; 0 for an empty list."""
    if not values:
        return 0
    up = 1
    down = 1
    for i in range(1, len(values)):
        diff = values[i] - values[i - 1]
        if diff > 0:
            up = down + 1
        elif diff < 0:
            down = up + 1
    return max(up, down)
