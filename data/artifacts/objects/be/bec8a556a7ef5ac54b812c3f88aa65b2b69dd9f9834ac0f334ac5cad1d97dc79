def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    up = [1] * n
    down = [1] * n
    for i, x in enumerate(values):
        for j in range(i):
            diff = x - values[j]
            if diff >= 2 and down[j] + 1 > up[i]:
                up[i] = down[j] + 1
            elif diff <= -2 and up[j] + 1 > down[i]:
                down[i] = up[j] + 1
    return max(max(up), max(down))
