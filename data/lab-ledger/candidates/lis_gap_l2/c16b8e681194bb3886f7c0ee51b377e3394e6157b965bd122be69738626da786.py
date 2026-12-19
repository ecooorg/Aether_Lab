def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if len(values) == 0:
        return 0
    t = []
    for x in values:
        a = 0
        b = len(t)
        while a < b:
            m = (a + b) // 2
            if t[m] <= x - 5:
                a = m + 1
            else:
                b = m
        if a == len(t):
            t.append(x)
        else:
            if x < t[a]:
                t[a] = x
    return len(t)
