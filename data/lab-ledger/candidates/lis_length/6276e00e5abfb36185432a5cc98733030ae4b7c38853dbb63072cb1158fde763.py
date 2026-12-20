def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    dp = []
    for x in values:
        l = 0
        r = len(dp)
        while l < r:
            m = (l + r) // 2
            if dp[m] < x:
                l = m + 1
            else:
                r = m
        if l == len(dp):
            dp.append(x)
        else:
            dp[l] = x
    return len(dp)
