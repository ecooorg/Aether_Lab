def max_subarray_sum(values):
    if len(values) == 0:
        return 0
    return max(sum(values[i:j]) for i in range(len(values)) for j in range(i + 1, len(values) + 1))
