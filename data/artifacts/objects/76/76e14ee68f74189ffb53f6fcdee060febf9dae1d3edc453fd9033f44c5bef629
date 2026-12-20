def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    up = [1] * len(values)
    down = [1] * len(values)
    res = 1
    for i, v in enumerate(values):
        for j in range(i):
            diff = v - values[j]
            if diff >= 2:
                if down[j] + 1 > up[i]:
                    up[i] = down[j] + 1
            elif diff <= -2:
                if up[j] + 1 > down[i]:
                    down[i] = up[j] + 1
        res = max(res, up[i], down[i])
    return res
