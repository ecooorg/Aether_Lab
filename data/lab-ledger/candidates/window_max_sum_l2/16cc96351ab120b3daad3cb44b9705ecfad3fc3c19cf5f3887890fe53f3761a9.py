def window_max_sum_l2(values):
    if len(values) < 5:
        return 0
    return max(sum(values[i:i + 5]) for i in range(len(values) - 5 + 1))
