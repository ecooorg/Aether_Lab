def max_subarray_sum(values):
    if len(values) == 0:
        return 0
    best = values[0]
    current = values[0]
    for value in values[1:]:
        current = max(value, current + value)
        best = max(best, current)
    return best
