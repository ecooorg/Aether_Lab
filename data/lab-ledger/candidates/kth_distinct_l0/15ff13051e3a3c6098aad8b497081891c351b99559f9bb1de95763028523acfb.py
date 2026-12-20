def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    unique_items = set(values)
    if unique_items:
        return min(unique_items)
    return 0
