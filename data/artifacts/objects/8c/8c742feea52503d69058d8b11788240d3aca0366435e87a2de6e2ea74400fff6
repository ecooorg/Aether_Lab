def lis_gap_l3(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 8; 0 for an empty list."""
    if not values:
        return 0
    tails = []
    for x in values:
        low = 0
        high = len(tails)
        while low < high:
            mid = (low + high) // 2
            if tails[mid] <= x - 8:
                low = mid + 1
            else:
                high = mid
        if low == len(tails):
            tails.append(x)
        elif x < tails[low]:
            tails[low] = x
    return len(tails)
