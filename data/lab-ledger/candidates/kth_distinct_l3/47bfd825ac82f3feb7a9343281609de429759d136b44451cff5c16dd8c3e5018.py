def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    s = set(values)
    if len(s) < 5:
        return 0
    l = list(s)
    l.sort()
    return l[4]
