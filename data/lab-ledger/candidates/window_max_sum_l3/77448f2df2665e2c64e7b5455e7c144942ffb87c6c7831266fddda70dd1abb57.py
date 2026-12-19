def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    if len(values) < 8:
        return 0
    accumulators = [sum(values[:8])]
    index = 8
    while index < len(values):
        accumulators.append(accumulators[-1] - values[index - 8] + values[index])
        index += 1
    return max(accumulators)
