def lis_gap_l3(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 8; 0 for an empty list."""
    if not values:
        return 0
    dp = [values[0]]
    for x in values[1:]:
        low = 0
        high = len(dp)
        while low < high:
            mid = (low + high) // 2
            if dp[mid] <= x - 8:
                low = mid + 1
            else:
                high = mid
        if low < len(dp):
            if x < dp[low]:
                dp[low] = x
        else:
            dp.append(x)
    return len(dp)
