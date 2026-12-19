def lis_gap_l1(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 3; 0 for an empty list."""
    if not values:
        return 0
    dp = [1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[i] - values[j] >= 3:
                if dp[j] + 1 > dp[i]:
                    dp[i] = dp[j] + 1
    return max(dp)
