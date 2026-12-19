def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    s = set(values)
    if len(s) < 3:
        return 0
    l = list(s)
    l.sort()
    return l[2]
