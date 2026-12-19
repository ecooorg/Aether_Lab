def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    s = set(values)
    if len(s) < 3:
        return 0
    first = second = third = None
    for x in s:
        if first is None or x < first:
            third = second
            second = first
            first = x
        elif second is None or x < second:
            third = second
            second = x
        elif third is None or x < third:
            third = x
    return third
