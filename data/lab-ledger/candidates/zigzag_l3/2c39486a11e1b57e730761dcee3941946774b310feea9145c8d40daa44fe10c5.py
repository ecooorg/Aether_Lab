def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    u = [1] * len(values)
    d = [1] * len(values)
    idx = 0
    while idx < len(values):
        prev = 0
        while prev < idx:
            if values[idx] - values[prev] >= 5 and d[prev] + 1 > u[idx]:
                u[idx] = d[prev] + 1
            if values[prev] - values[idx] >= 5 and u[prev] + 1 > d[idx]:
                d[idx] = u[prev] + 1
            prev += 1
        idx += 1
    best = 0
    idx = 0
    while idx < len(values):
        if u[idx] > best:
            best = u[idx]
        if d[idx] > best:
            best = d[idx]
        idx += 1
    return best
