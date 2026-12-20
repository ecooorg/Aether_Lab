def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    unique_vals = list(set(values))
    if len(unique_vals) < 5:
        return 0
    unique_vals.sort()
    return unique_vals[4]
