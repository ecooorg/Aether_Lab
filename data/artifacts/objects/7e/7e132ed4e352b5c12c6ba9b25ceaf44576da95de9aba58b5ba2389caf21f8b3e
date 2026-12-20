def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    unique = set(values)
    if len(unique) < 2:
        return 0
    first = min(unique)
    unique.discard(first)
    return min(unique)
