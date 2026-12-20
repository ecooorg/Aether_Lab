def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    up = [1] * n
    down = [1] * n
    for i in range(n):
        for j in range(i):
            diff = values[i] - values[j]
            if diff >= 2:
                if down[j] + 1 > up[i]:
                    up[i] = down[j] + 1
            elif diff <= -2:
                if up[j] + 1 > down[i]:
                    down[i] = up[j] + 1
    ans = 0
    for i in range(n):
        if up[i] > ans:
            ans = up[i]
        if down[i] > ans:
            ans = down[i]
    return ans
