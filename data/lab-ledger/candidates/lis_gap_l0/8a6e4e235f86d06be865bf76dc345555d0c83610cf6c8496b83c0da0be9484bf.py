def lis_gap_l0(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 2; 0 for an empty list."""
    if not values:
        return 0
    best = [0] * len(values)
    max_len = 0
    for i in range(len(values)):
        current_max = 0
        for j in range(i):
            if values[j] <= values[i] - 2:
                if best[j] > current_max:
                    current_max = best[j]
        best[i] = current_max + 1
        if best[i] > max_len:
            max_len = best[i]
    return max_len
