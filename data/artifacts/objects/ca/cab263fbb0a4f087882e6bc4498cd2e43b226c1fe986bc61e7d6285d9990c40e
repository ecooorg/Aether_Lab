def window_max_sum_l0(values):
    if len(values) < 2:
        return 0
    total = sum(values[:2])
    best = total
    for i in range(2, len(values)):
        total = total + values[i] - values[i - 2]
        if total > best:
            best = total
    return best
