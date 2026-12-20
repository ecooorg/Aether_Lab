def zigzag_l0(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 1; 0 for an empty list."""
    if not values:
        return 0
    p = 1
    m = 1
    for i in range(1, len(values)):
        if values[i] > values[i - 1]:
            p = m + 1
        elif values[i] < values[i - 1]:
            m = p + 1
    return max(p, m)
