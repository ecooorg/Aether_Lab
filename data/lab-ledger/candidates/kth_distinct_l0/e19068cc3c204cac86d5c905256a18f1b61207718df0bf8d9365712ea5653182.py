def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    u = set(values)
    if not u:
        return 0
    m = min(u)
    return m
