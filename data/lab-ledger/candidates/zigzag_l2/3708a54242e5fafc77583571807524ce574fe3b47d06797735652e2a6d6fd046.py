def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    up = [1] * n
    down = [1] * n
    result = 1
    for i in range(n):
        for j in range(i):
            diff = values[i] - values[j]
            if diff >= 3:
                if down[j] + 1 > up[i]:
                    up[i] = down[j] + 1
            elif diff <= -3:
                if up[j] + 1 > down[i]:
                    down[i] = up[j] + 1
        if up[i] > result:
            result = up[i]
        if down[i] > result:
            result = down[i]
    return result
