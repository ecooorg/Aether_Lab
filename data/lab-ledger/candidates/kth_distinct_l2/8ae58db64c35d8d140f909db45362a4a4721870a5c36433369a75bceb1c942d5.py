def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_sorted = sorted(set(values))
    if len(unique_sorted) > 2:
        return unique_sorted[2]
    return 0
