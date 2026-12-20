def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    u = set(values)
    if len(u) < 2:
        return 0
    m1 = min(u)
    u.discard(m1)
    return min(u)
