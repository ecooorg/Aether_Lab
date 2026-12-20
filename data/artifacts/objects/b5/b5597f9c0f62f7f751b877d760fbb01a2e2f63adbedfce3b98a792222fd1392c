def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    dp = [0] * len(values)
    count = 0
    for x in values:
        low = 0
        high = count
        while low < high:
            mid = (low + high) // 2
            if dp[mid] <= x - 5:
                low = mid + 1
            else:
                high = mid
        if low == count:
            dp[count] = x
            count = count + 1
        else:
            if x < dp[low]:
                dp[low] = x
    return count
