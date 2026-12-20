def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    u = [1] * len(values)
    d = [1] * len(values)
    best = 0
    for i, x in enumerate(values):
        for j in range(i):
            y = values[j]
            if x - y >= 5:
                cand = d[j] + 1
                if cand > u[i]:
                    u[i] = cand
            if y - x >= 5:
                cand = u[j] + 1
                if cand > d[i]:
                    d[i] = cand
        if u[i] > best:
            best = u[i]
        if d[i] > best:
            best = d[i]
    return best
