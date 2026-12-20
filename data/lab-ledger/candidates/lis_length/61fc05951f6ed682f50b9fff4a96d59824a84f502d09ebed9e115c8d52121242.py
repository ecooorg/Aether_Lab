def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        low = 0
        high = len(tails) - 1
        found = -1
        while low <= high:
            mid = (low + high) // 2
            if tails[mid] >= x:
                found = mid
                high = mid - 1
            else:
                low = mid + 1
        if found == -1:
            tails.append(x)
        else:
            tails[found] = x
    return len(tails)
