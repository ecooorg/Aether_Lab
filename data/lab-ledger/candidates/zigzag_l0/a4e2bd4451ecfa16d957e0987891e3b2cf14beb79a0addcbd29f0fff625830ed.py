def zigzag_l0(values):
    if not values:
        return 0
    u = 1
    d = 1
    for i in range(1, len(values)):
        if values[i] > values[i - 1]:
            u = d + 1
        elif values[i] < values[i - 1]:
            d = u + 1
    return u if u > d else d
