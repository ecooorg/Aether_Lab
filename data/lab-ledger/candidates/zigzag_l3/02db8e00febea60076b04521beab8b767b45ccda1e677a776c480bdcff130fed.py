def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    u = [1] * len(values)
    d = [1] * len(values)
    m = 1
    for i, v in enumerate(values):
        ui = 1
        di = 1
        for j in range(i):
            diff = v - values[j]
            if diff >= 5:
                if d[j] + 1 > ui:
                    ui = d[j] + 1
            elif diff <= -5:
                if u[j] + 1 > di:
                    di = u[j] + 1
        u[i] = ui
        d[i] = di
        if ui > m:
            m = ui
        if di > m:
            m = di
    return m
