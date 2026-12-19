def kth_distinct_l2(values):
    ordered = sorted(set(values))
    if len(ordered) < 3:
        return 0
    return ordered[2]
