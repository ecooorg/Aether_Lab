def lis_gap_l0(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 2; 0 for an empty list."""
    if not values:
        return 0
    ans = 0
    dp = [0] * len(values)
    for i in range(len(values)):
        best = 0
        for j in range(i):
            if values[j] + 2 <= values[i]:
                if dp[j] > best:
                    best = dp[j]
        dp[i] = best + 1
        if dp[i] > ans:
            ans = dp[i]
    return ans
