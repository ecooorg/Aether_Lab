def lis_gap_l0(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 2; 0 for an empty list."""
    if not values:
        return 0
    dp = [1] * len(values)
    best = 0
    for i in range(len(values)):
        current_max = 0
        v_i = values[i]
        for j in range(i):
            if v_i >= values[j] + 2:
                if dp[j] > current_max:
                    current_max = dp[j]
        dp[i] = current_max + 1
        if dp[i] > best:
            best = dp[i]
    return best
