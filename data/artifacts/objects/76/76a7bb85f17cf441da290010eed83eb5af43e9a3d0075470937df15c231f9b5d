def zigzag_l0(values):
    if not values:
        return 0
    t = (1, 1)
    for i in range(1, len(values)):
        if values[i] > values[i - 1]:
            t = (t[1] + 1, t[1])
        elif values[i] < values[i - 1]:
            t = (t[0], t[0] + 1)
    return max(t)
