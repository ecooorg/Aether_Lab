def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    u = 1
    d = 1
    best_u = [1] * len(values)
    best_d = [1] * len(values)
    for i, vi in enumerate(values):
        cu = 1
        cd = 1
        for j in range(i):
            vj = values[j]
            if vi - vj >= 3:
                if best_d[j] + 1 > cu:
                    cu = best_d[j] + 1
            if vj - vi >= 3:
                if best_u[j] + 1 > cd:
                    cd = best_u[j] + 1
        best_u[i] = cu
        best_d[i] = cd
    return max(best_u + best_d)
