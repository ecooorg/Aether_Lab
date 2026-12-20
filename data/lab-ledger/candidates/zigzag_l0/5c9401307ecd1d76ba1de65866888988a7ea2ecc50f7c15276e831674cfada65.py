def zigzag_l0(values):
    n = len(values)
    if n == 0:
        return 0
    u = 1
    d = 1
    for i in range(1, n):
        if values[i] > values[i - 1]:
            u = d + 1
        elif values[i] < values[i - 1]:
            d = u + 1
    return max(u, d)
