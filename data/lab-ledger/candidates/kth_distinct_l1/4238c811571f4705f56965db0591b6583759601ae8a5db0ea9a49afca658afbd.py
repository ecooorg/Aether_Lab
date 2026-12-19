def kth_distinct_l1(values):
    unique_sorted = sorted(set(values))
    if len(unique_sorted) > 1:
        return unique_sorted[1]
    return 0
