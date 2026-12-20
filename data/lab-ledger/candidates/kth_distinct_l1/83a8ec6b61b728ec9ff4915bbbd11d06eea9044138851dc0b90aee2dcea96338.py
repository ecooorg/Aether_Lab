def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    unique_vals = list(set(values))
    if len(unique_vals) < 2:
        return 0
    unique_vals.sort()
    return unique_vals[1]
