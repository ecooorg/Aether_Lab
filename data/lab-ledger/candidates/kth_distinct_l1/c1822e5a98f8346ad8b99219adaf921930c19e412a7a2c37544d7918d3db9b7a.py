def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    unique_values = sorted(list(set(values)))
    if len(unique_values) >= 2:
        return unique_values[1]
    return 0
