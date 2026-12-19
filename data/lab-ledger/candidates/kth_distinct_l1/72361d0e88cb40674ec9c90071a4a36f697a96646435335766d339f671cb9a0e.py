def kth_distinct_l1(values):
    ordered = sorted(set(values))
    if len(ordered) < 2:
        return 0
    return ordered[1]
