def kth_distinct_l0(values):
    ordered = sorted(set(values))
    if len(ordered) < 1:
        return 0
    return ordered[0]
