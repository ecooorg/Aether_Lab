def window_max_sum_l3(values):
    if len(values) < 8:
        return 0
    return max(sum(values[i:i + 8]) for i in range(len(values) - 8 + 1))
