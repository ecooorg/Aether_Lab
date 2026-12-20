def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    u = [1] * len(values)
    d = [1] * len(values)
    res = 0
    for i, vi in enumerate(values):
        ui = 1
        di = 1
        for j in range(i):
            vj = values[j]
            if vi - vj >= 3:
                cand = d[j] + 1
                if cand > ui:
                    ui = cand
            elif vj - vi >= 3:
                cand = u[j] + 1
                if cand > di:
                    di = cand
        u[i] = ui
        d[i] = di
        if ui > res:
            res = ui
        if di > res:
            res = di
    return res
