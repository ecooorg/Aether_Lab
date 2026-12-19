def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_values = sorted(list(set(values)))
    return unique_values[2] if len(unique_values) >= 3 else 0
