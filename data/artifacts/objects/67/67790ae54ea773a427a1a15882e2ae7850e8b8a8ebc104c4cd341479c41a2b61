def lis_gap_l3(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 8; 0 for an empty list."""
    if not values:
        return 0
    dp = []
    for x in values:
        low = 0
        high = len(dp)
        while low < high:
            mid = (low + high) // 2
            if dp[mid] <= x - 8:
                low = mid + 1
            else:
                high = mid
        if low == len(dp):
            dp.append(x)
        else:
            if x < dp[low]:
                dp[low] = x
    return len(dp)
