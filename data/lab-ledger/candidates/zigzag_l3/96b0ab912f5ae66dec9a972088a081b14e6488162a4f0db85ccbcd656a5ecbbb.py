def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    u = [1] * len(values)
    d = [1] * len(values)
    best = 1
    for i, x in enumerate(values):
        ui = u[i]
        di = d[i]
        for j in range(i + 1, len(values)):
            y = values[j]
            if y - x >= 5:
                cand = ui + 1
                if cand > d[j]:
                    d[j] = cand
                    if cand > best:
                        best = cand
            if x - y >= 5:
                cand = di + 1
                if cand > u[j]:
                    u[j] = cand
                    if cand > best:
                        best = cand
    return best
