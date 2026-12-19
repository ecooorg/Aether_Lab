def lis_gap_l1(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 3; 0 for an empty list."""
    if not values:
        return 0
    dp = []
    for v in values:
        best = -1
        for i in range(len(dp) - 1, -1, -1):
            if dp[i] <= v - 3:
                best = i + 1
                break
        if best == -1:
            best = 0
        if best == len(dp):
            dp.append(v)
        elif v < dp[best]:
            dp[best] = v
    return len(dp)
