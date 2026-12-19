def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        l = [t for t in tails if t < x]
        idx = len(l)
        if idx < len(tails):
            tails[idx] = x
        else:
            tails.append(x)
    return len(tails)
