def lis_gap_l1(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 3; 0 for an empty list."""
    if not values:
        return 0
    dp = []
    for v in values:
        low = 0
        high = len(dp)
        while low < high:
            mid = (low + high) // 2
            if dp[mid] <= v - 3:
                low = mid + 1
            else:
                high = mid
        if low == len(dp):
            dp.append(v)
        else:
            if v < dp[low]:
                dp[low] = v
    return len(dp)
