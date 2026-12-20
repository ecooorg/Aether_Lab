def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    tails = []
    for x in values:
        low = 0
        high = len(tails)
        while low < high:
            mid = (low + high) // 2
            if tails[mid] <= x - 5:
                low = mid + 1
            else:
                high = mid
        if low < len(tails):
            if x < tails[low]:
                tails[low] = x
        else:
            tails.append(x)
    return len(tails)
