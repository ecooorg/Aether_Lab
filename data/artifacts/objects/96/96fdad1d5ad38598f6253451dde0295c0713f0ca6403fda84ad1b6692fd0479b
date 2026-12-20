def zigzag_l0(values):
    if not values:
        return 0
    up = 1
    down = 1
    for i in range(1, len(values)):
        if values[i] > values[i - 1] and abs(values[i] - values[i - 1]) >= 1:
            up = down + 1
        elif values[i] < values[i - 1] and abs(values[i] - values[i - 1]) >= 1:
            down = up + 1
    return max(up, down)
