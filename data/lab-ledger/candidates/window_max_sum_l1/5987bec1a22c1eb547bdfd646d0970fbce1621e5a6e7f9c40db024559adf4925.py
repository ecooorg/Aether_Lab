def window_max_sum_l1(values):
    if len(values) < 3:
        return 0
    total = sum(values[:3])
    best = total
    for i in range(3, len(values)):
        total = total + values[i] - values[i - 3]
        if total > best:
            best = total
    return best
