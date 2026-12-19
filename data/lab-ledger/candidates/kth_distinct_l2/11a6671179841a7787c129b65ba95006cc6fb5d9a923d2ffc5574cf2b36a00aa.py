def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    s = set()
    for x in values:
        s.add(x)
    if len(s) < 3:
        return 0
    m1 = min(s)
    s.discard(m1)
    m2 = min(s)
    s.discard(m2)
    return min(s)
