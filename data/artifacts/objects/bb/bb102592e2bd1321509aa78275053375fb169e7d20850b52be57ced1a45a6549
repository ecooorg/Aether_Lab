def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique = set(values)
    if len(unique) < 3:
        return 0
    first = min(unique)
    unique.discard(first)
    second = min(unique)
    unique.discard(second)
    return min(unique)
