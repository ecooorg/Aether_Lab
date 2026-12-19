def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    unique_vals = sorted(list(set(values)))
    if len(unique_vals) < 1:
        return 0
    return unique_vals[0]
