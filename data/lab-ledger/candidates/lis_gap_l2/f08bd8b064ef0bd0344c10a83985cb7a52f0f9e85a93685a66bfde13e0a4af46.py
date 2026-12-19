def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    dp = [0] * len(values)
    for i, val in enumerate(values):
        mx = 0
        for j in range(i):
            if val - values[j] >= 5:
                if dp[j] > mx:
                    mx = dp[j]
        dp[i] = mx + 1
    return max(dp)
