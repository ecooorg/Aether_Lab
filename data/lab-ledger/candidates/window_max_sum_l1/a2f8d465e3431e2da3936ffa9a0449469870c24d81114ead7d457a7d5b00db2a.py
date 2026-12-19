def window_max_sum_l1(values):
    if len(values) < 3:
        return 0
    return max(sum(values[i:i + 3]) for i in range(len(values) - 3 + 1))
