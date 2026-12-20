def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for item in values:
        l = 0
        r = len(tails)
        while l < r:
            m = (l + r) // 2
            if tails[m] < item:
                l = m + 1
            else:
                r = m
        if l == len(tails):
            tails.append(item)
        else:
            tails[l] = item
    return len(tails)
