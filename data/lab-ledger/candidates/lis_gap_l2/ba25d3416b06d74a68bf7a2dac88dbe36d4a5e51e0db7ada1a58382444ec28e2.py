def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    best = 0
    stack = [(values[0], 1)]
    for x in values[1:]:
        max_len = 1
        for v, l in stack:
            if x - v >= 5 and l + 1 > max_len:
                max_len = l + 1
        stack.append((x, max_len))
        if max_len > best:
            best = max_len
    return max(1, best) if values else 0
