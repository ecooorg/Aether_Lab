def lis_gap_l0(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 2; 0 for an empty list."""
    if not values:
        return 0
    tails = []
    for x in values:
        low = 0
        high = len(tails)
        while low < high:
            mid = (low + high) // 2
            if tails[mid][1] <= x - 2:
                low = mid + 1
            else:
                high = mid
        if low == 0 or x >= tails[low - 1][1] + 2:
            length = low + 1
            if low < len(tails):
                if x < tails[low][1]:
                    tails[low] = (length, x)
            else:
                tails.append((length, x))
    return len(tails)
