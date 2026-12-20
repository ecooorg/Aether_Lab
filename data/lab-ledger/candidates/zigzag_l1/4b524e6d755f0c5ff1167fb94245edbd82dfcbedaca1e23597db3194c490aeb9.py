def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    dp = [[1, 1] for x in values]
    for i, x in enumerate(values):
        for j in range(i):
            d = x - values[j]
            if d >= 2:
                dp[i][0] = max(dp[i][0], dp[j][1] + 1)
            elif d <= -2:
                dp[i][1] = max(dp[i][1], dp[j][0] + 1)
    return max(max(p) for p in dp)
