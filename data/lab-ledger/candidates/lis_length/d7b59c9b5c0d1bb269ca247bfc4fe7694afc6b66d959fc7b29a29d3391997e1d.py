def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    dp = []
    for x in values:
        low = 0
        high = len(dp)
        while low < high:
            mid = (low + high) // 2
            if dp[mid] >= x:
                high = mid
            else:
                low = mid + 1
        if low == len(dp):
            dp.append(x)
        else:
            dp[low] = x
    return len(dp)
