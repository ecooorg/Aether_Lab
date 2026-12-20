def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        if not tails:
            tails.append(x)
        elif tails[-1] < x:
            tails.append(x)
        else:
            low = 0
            high = len(tails) - 1
            while low <= high:
                mid = (low + high) // 2
                if tails[mid] < x:
                    low = mid + 1
                else:
                    high = mid - 1
            tails[low] = x
    return len(tails)
