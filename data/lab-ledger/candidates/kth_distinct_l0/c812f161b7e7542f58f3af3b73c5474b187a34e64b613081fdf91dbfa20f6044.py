def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    unique_values = list(set(values))
    if len(unique_values) < 1:
        return 0
    unique_values.sort()
    return unique_values[0]
