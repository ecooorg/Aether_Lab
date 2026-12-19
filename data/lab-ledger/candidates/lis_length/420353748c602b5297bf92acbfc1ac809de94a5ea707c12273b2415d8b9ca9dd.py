def lis_length(values):
    """Length of the longest strictly increasing subsequence (not necessarily contiguous)."""
    tails = []
    for x in values:
        if not tails:
            tails.append(x)
        else:
            low = 0
            high = len(tails) - 1
            ans = len(tails)
            if tails[high] < x:
                tails.append(x)
            else:
                while low <= high:
                    mid = (low + high) // 2
                    if tails[mid] >= x:
                        ans = mid
                        high = mid - 1
                    else:
                        low = mid + 1
                tails[ans] = x
    return len(tails)
