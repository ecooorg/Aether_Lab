def window_max_sum_l3(values):
    if len(values) < 8:
        return 0
    windows = [sum(values[i:i+8]) for i in range(len(values) - 7)]
    maximum = windows[0]
    for value in windows:
        if value > maximum:
            maximum = value
    return maximum
