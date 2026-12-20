def lis_gap_l3(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 8; 0 for an empty list."""
    chain = []
    for val in values:
        low = 0
        high = len(chain)
        while low < high:
            mid = (low + high) // 2
            if chain[mid][1] <= val - 8:
                low = mid + 1
            else:
                high = mid
        if low > 0:
            prev_max = chain[low - 1][0]
        else:
            prev_max = 0
        new_len = prev_max + 1
        if low < len(chain):
            if val < chain[low][1]:
                chain[low] = (new_len, val)
        else:
            chain.append((new_len, val))
    if not chain:
        return 0
    return chain[-1][0]
