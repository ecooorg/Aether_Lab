def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    dp = [(1, 1)] * len(values)
    for i, x in enumerate(values):
        best_up, best_down = 1, 1
        for j in range(i):
            diff = x - values[j]
            prev_up, prev_down = dp[j]
            if diff >= 2 and prev_down + 1 > best_up:
                best_up = prev_down + 1
            elif diff <= -2 and prev_up + 1 > best_down:
                best_down = prev_up + 1
        dp[i] = (best_up, best_down)
    return max(max(u, d) for u, d in dp)
