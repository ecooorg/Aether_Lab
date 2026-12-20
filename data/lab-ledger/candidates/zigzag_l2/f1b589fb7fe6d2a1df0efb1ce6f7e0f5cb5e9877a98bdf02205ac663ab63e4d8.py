def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    up = [1] * n
    down = [1] * n
    res = 0
    i = 0
    while i < n:
        vi = values[i]
        j = 0
        while j < i:
            vj = values[j]
            diff = vi - vj
            if diff >= 3 and down[j] + 1 > up[i]:
                up[i] = down[j] + 1
            elif diff <= -3 and up[j] + 1 > down[i]:
                down[i] = up[j] + 1
            j += 1
        if up[i] > res:
            res = up[i]
        if down[i] > res:
            res = down[i]
        i += 1
    return res
