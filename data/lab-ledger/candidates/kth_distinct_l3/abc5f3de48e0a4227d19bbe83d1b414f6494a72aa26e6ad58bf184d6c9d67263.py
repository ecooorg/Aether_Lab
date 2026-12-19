def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    s = set(values)
    if len(s) < 5:
        return 0
    m = []
    for x in s:
        m.append(x)
        m.sort()
        if len(m) > 5:
            m.pop()
    return m[4]
