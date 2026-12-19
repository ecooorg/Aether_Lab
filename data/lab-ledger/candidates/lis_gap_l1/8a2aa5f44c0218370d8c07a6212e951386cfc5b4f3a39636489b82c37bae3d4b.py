def lis_gap_l1(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 3; 0 for an empty list."""
    if not values:
        return 0
    t = []
    for x in values:
        l = 0
        r = len(t)
        while l < r:
            m = (l + r) // 2
            if t[m] <= x - 3:
                l = m + 1
            else:
                r = m
        if l == len(t):
            t.append(x)
        else:
            if x < t[l]:
                t[l] = x
    return len(t)
