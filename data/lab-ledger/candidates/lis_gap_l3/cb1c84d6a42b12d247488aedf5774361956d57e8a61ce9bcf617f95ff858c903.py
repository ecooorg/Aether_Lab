def lis_gap_l3(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 8; 0 for an empty list."""
    if not values:
        return 0
    dp = [1] * len(values)
    best = 1
    for i in range(len(values)):
        val_i = values[i]
        curr = dp[i]
        for j in range(i):
            if val_i - values[j] >= 8:
                cand = dp[j] + 1
                if cand > curr:
                    curr = cand
        dp[i] = curr
        if curr > best:
            best = curr
    return best
