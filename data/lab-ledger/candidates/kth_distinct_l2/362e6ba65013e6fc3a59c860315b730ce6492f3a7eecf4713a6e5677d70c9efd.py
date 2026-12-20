def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    first = None
    second = None
    third = None
    for x in values:
        if first is None:
            first = x
        elif x < first:
            third = second
            second = first
            first = x
        elif x > first:
            if second is None:
                second = x
            elif x < second:
                third = second
                second = x
            elif x > second:
                if third is None:
                    third = x
                elif x < third:
                    third = x
    if third is None:
        return 0
    return third
