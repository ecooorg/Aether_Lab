def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    up = [1] * len(values)
    down = [1] * len(values)
    res = 1
    for i, x in enumerate(values):
        ui = up[i]
        di = down[i]
        for j in range(i):
            diff = x - values[j]
            if diff >= 3:
                val = down[j] + 1
                if val > ui:
                    ui = val
            elif diff <= -3:
                val = up[j] + 1
                if val > di:
                    di = val
        up[i] = ui
        down[i] = di
        if ui > res:
            res = ui
        if di > res:
            res = di
    return res
