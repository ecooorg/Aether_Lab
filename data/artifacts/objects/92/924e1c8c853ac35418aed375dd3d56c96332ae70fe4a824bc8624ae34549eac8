def lis_gap_l0(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 2; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    dp = [1] * n
    for i in range(1, n):
        for j in range(i):
            if values[i] - values[j] >= 2:
                if dp[j] + 1 > dp[i]:
                    dp[i] = dp[j] + 1
    best = 0
    for x in dp:
        if x > best:
            best = x
    return best
