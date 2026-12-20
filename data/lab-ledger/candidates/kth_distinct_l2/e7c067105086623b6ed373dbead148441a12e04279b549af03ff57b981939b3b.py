def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_set = set(values)
    if len(unique_set) < 3:
        return 0
    first = min(unique_set)
    unique_set.discard(first)
    second = min(unique_set)
    unique_set.discard(second)
    return min(unique_set)
