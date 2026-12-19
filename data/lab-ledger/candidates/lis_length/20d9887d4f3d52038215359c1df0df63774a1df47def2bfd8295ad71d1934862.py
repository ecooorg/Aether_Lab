def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        low = 0
        high = len(tails)
        while low < high:
            mid = (low + high) // 2
            if tails[mid] < x:
                low = mid + 1
            else:
                high = mid
        if low < len(tails):
            tails[low] = x
        else:
            tails.append(x)
    return len(tails)
