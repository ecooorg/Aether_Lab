def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_values = []
    for v in values:
        if v not in unique_values:
            unique_values.append(v)
    if len(unique_values) < 3:
        return 0
    unique_values.sort()
    return unique_values[2]
