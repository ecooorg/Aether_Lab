def lis_gap_l1(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 3; 0 for an empty list."""
    if not values:
        return 0
    dp = []
    for x in values:
        l = 0
        r = len(dp)
        while l < r:
            m = (l + r) // 2
            if dp[m] <= x - 3:
                l = m + 1
            else:
                r = m
        if l == len(dp):
            dp.append(x)
        elif x < dp[l]:
            dp[l] = x
    return len(dp)
