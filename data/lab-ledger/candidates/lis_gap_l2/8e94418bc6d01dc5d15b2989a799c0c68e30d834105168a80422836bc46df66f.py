def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if len(values) == 0:
        return 0
    t = []
    for v in values:
        l = 0
        h = len(t)
        while l < h:
            m = (l + h) // 2
            if t[m] <= v - 5:
                l = m + 1
            else:
                h = m
        if l == len(t):
            t.append(v)
        else:
            if v < t[l]:
                t[l] = v
    return len(t)
