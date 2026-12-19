def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    dp = [1] * len(values)
    max_len = 0
    for i in range(len(values)):
        current_max = 0
        for j in range(i):
            if values[i] >= values[j] + 5:
                if dp[j] > current_max:
                    current_max = dp[j]
        dp[i] = current_max + 1
        if dp[i] > max_len:
            max_len = dp[i]
    return max_len
