def window_max_sum_l3(values):
    if len(values) < 8:
        return 0
    limit = len(values) - 7
    candidates = [sum(values[i:i + 8]) for i in range(limit)]
    max_val = candidates[0]
    for val in candidates:
        if val > max_val:
            max_val = val
    return max_val
