def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_values = set(values)
    if len(unique_values) < 3:
        return 0
    first = min(unique_values)
    unique_values.discard(first)
    second = min(unique_values)
    unique_values.discard(second)
    return min(unique_values)
