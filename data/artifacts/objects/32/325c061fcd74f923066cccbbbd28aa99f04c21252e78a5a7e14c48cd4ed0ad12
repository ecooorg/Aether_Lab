def lis_gap_l3(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 8; 0 for an empty list."""
    if not values:
        return 0
    tails = []
    for x in values:
        idx = 0
        while idx < len(tails) and tails[idx] <= x - 8:
            idx += 1
        if idx == len(tails):
            tails.append(x)
        elif x < tails[idx]:
            tails[idx] = x
    return len(tails)
