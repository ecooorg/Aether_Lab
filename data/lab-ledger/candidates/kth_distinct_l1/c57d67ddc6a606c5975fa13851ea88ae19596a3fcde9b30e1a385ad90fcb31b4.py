def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    distinct_vals = sorted(set(values))
    if len(distinct_vals) < 2:
        return 0
    return distinct_vals[1]
