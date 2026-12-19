def lis_gap_l1(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 3; 0 for an empty list."""
    if not values:
        return 0
    dp = []
    for v in values:
        idx = 0
        while idx < len(dp) and dp[idx] <= v - 3:
            idx = idx + 1
        if idx == len(dp):
            dp.append(v)
        elif v < dp[idx]:
            dp[idx] = v
    return len(dp)
