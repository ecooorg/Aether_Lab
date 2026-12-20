def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    piles = []
    for val in values:
        l = 0
        r = len(piles)
        while l < r:
            m = (l + r) // 2
            if piles[m] < val:
                l = m + 1
            else:
                r = m
        if l == len(piles):
            piles.append(val)
        else:
            piles[l] = val
    return len(piles)
