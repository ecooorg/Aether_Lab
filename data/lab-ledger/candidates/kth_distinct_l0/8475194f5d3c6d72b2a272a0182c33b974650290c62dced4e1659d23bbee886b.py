def kth_distinct_l0(values):
    """The 1-th smallest distinct value; 0 if there are fewer than 1 distinct values."""
    u = []
    for x in values:
        if x not in u:
            u.append(x)
    if not u:
        return 0
    m = u[0]
    for x in u:
        if x < m:
            m = x
    return m
