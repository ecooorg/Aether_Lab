def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    dp = [0] * len(values)
    for i in range(len(values)):
        cur = 1
        for j in range(i):
            if values[i] - values[j] >= 5:
                if dp[j] + 1 > cur:
                    cur = dp[j] + 1
        dp[i] = cur
    return max(dp)
