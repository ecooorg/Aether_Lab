def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    u = [1] * len(values)
    d = [1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[i] - values[j] >= 5:
                if d[j] + 1 > u[i]:
                    u[i] = d[j] + 1
            if values[j] - values[i] >= 5:
                if u[j] + 1 > d[i]:
                    d[i] = u[j] + 1
    m = 0
    for i in range(len(values)):
        if u[i] > m:
            m = u[i]
        if d[i] > m:
            m = d[i]
    return m
