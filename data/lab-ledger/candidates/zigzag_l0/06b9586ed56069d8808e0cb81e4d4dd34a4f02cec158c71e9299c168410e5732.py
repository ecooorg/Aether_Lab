def zigzag_l0(values):
    if not values:
        return 0
    u = 1
    d = 1
    for x, y in [[values[i - 1], values[i]] for i in range(1, len(values))]:
        if y > x:
            u = d + 1
        elif y < x:
            d = u + 1
    return max(u, d)
