def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    unique_values = set(values)
    if len(unique_values) == 0:
        return 0
    return min(unique_values)
