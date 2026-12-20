def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    dp = [1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[i] - values[j] >= 5:
                if dp[j] + 1 > dp[i]:
                    dp[i] = dp[j] + 1
    return max(dp)
