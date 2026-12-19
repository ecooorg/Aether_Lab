def lis_gap_l0(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 2; 0 for an empty list."""
    if not values:
        return 0
    best = []
    for x in values:
        low = 0
        high = len(best)
        while low < high:
            mid = (low + high) // 2
            if best[mid] <= x - 2:
                low = mid + 1
            else:
                high = mid
        idx = low - 1
        length = idx + 2
        if length > len(best):
            best.append(x)
        else:
            if x < best[length - 1]:
                best[length - 1] = x
    return len(best)
