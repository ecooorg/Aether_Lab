def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    ans = []
    for val in values:
        l = 0
        r = len(ans)
        while l < r:
            m = (l + r) // 2
            if ans[m] <= val - 5:
                l = m + 1
            else:
                r = m
        if l == len(ans):
            ans.append(val)
        else:
            if val < ans[l]:
                ans[l] = val
    return len(ans)
