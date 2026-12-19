def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        i = 0
        j = len(tails)
        while i < j:
            m = (i + j) // 2
            if tails[m] < x:
                i = m + 1
            else:
                j = m
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)
