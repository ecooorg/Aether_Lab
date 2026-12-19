def lis_gap_l1(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 3; 0 for an empty list."""
    if not values:
        return 0
    tails = []
    for x in values:
        l = 0
        r = len(tails)
        while l < r:
            m = (l + r) // 2
            if tails[m] <= x - 3:
                l = m + 1
            else:
                r = m
        if l == len(tails):
            tails.append(x)
        elif x < tails[l]:
            tails[l] = x
    return len(tails)
