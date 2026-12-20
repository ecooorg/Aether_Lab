def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    u = sorted(list(set(values)))
    if len(u) < 1:
        return 0
    return u[0]
