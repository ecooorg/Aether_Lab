def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        low = 0
        high = len(tails) - 1
        idx = len(tails)
        while low <= high:
            mid = (low + high) // 2
            if tails[mid] >= x:
                idx = mid
                high = mid - 1
            else:
                low = mid + 1
        if idx == len(tails):
            tails.append(x)
        else:
            tails[idx] = x
    return len(tails)
