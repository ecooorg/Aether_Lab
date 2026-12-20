def zigzag_l0(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 1; 0 for an empty list."""
    if not values:
        return 0
    up = 1
    down = 1
    v_prev = values[0]
    for v in values[1:]:
        d = v - v_prev
        v_prev = v
        if d >= 1:
            up = down + 1
        elif d <= -1:
            down = up + 1
    return max(up, down)
