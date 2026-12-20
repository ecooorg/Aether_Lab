def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    unique_vals = []
    for x in values:
        if x not in unique_vals:
            unique_vals.append(x)
    if not unique_vals:
        return 0
    smallest = unique_vals[0]
    for x in unique_vals:
        if x < smallest:
            smallest = x
    return smallest
