def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    s = set()
    for v in values:
        s.add(v)
    if len(s) < 3:
        return 0
    m1 = m2 = m3 = None
    for v in s:
        if m1 is None or v < m1:
            m3 = m2
            m2 = m1
            m1 = v
        elif m2 is None or v < m2:
            m3 = m2
            m2 = v
        elif m3 is None or v < m3:
            m3 = v
    return m3
