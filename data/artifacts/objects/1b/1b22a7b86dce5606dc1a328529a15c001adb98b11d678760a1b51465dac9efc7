def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    up = [1] * n
    down = [1] * n
    for i in range(n):
        vi = values[i]
        upi = up[i]
        downi = down[i]
        for j in range(i):
            diff = vi - values[j]
            if diff >= 3:
                val = down[j] + 1
                if val > upi:
                    upi = val
            elif diff <= -3:
                val = up[j] + 1
                if val > downi:
                    downi = val
        up[i] = upi
        down[i] = downi
    res = 0
    for i in range(n):
        if up[i] > res:
            res = up[i]
        if down[i] > res:
            res = down[i]
    return res
