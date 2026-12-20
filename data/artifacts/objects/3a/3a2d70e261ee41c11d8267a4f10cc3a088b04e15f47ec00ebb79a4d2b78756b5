def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    n = len(values)
    if n == 0:
        return 0
    up = [1] * n
    down = [1] * n
    for i in range(n):
        for j in range(i):
            diff = values[i] - values[j]
            if diff >= 5:
                if down[j] + 1 > up[i]:
                    up[i] = down[j] + 1
            elif diff <= -5:
                if up[j] + 1 > down[i]:
                    down[i] = up[j] + 1
    ans = 0
    for x in up:
        if x > ans:
            ans = x
    for x in down:
        if x > ans:
            ans = x
    return ans
