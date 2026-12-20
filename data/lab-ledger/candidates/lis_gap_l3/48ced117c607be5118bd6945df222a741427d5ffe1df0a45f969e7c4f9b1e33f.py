def lis_gap_l3(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 8; 0 for an empty list."""
    if not values:
        return 0
    dp = [1] * len(values)
    for i, x in enumerate(values):
        for j, y in enumerate(values[:i]):
            if x - y >= 8 and dp[j] + 1 > dp[i]:
                dp[i] = dp[j] + 1
    return max(dp)
