def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    u = 1
    d = 1
    t_u = [1] * len(values)
    t_d = [1] * len(values)
    for i, x in enumerate(values):
        max_u = 1
        max_d = 1
        for j in range(i):
            prev = values[j]
            if x - prev >= 5:
                if t_d[j] + 1 > max_u:
                    max_u = t_d[j] + 1
            if prev - x >= 5:
                if t_u[j] + 1 > max_d:
                    max_d = t_u[j] + 1
        t_u[i] = max_u
        t_d[i] = max_d
        if max_u > u:
            u = max_u
        if max_d > d:
            d = max_d
    return u if u > d else d
