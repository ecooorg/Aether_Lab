def window_max_sum_l0(values):
    if len(values) < 2:
        return 0
    return max(sum(values[i:i + 2]) for i in range(len(values) - 2 + 1))
