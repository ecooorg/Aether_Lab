def kth_distinct_l1(values):
    unique_vals = set(values)
    if len(unique_vals) < 2:
        return 0
    first = min(unique_vals)
    unique_vals.discard(first)
    return min(unique_vals)
