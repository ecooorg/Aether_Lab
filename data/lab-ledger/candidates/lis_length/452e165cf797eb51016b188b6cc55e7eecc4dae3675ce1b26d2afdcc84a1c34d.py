def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        if not tails or x > tails[-1]:
            tails.append(x)
        else:
            low = 0
            high = len(tails) - 1
            best = high
            while low <= high:
                mid = (low + high) // 2
                if tails[mid] >= x:
                    best = mid
                    high = mid - 1
                else:
                    low = mid + 1
            tails[best] = x
    return len(tails)
