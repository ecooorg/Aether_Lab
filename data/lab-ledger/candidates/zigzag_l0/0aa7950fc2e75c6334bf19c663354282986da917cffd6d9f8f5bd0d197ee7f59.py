def zigzag_l0(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 1; 0 for an empty list."""
    if not values:
        return 0
    ans = 1
    last = values[0]
    state = 0
    for v in values:
        if state == 0:
            if v > last:
                ans += 1
                last = v
                state = 1
            elif v < last:
                ans += 1
                last = v
                state = 2
            else:
                last = v
        elif state == 1:
            if v < last:
                ans += 1
                last = v
                state = 2
            elif v >= last:
                last = v
        elif state == 2:
            if v > last:
                ans += 1
                last = v
                state = 1
            elif v <= last:
                last = v
    return ans if ans > 1 else (1 if values else 0)
