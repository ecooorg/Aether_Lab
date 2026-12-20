def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    n = len(values)
    if n == 0:
        return 0
    up = [1] * n
    down = [1] * n
    for i in range(n):
        for j in range(i):
            val_i = values[i]
            val_j = values[j]
            if val_i - val_j >= 2:
                if down[j] + 1 > up[i]:
                    up[i] = down[j] + 1
            elif val_j - val_i >= 2:
                if up[j] + 1 > down[i]:
                    down[i] = up[j] + 1
    res = 1
    for i in range(n):
        if up[i] > res:
            res = up[i]
        if down[i] > res:
            res = down[i]
    return res
