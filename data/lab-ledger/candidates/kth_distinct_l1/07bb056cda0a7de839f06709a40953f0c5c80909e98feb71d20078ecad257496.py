def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    unique = list(set(values))
    if len(unique) < 2:
        return 0
    unique.sort()
    return unique[1]
