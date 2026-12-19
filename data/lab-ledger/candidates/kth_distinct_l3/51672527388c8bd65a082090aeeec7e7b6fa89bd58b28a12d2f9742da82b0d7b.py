def kth_distinct_l3(values):
    ordered = sorted(set(values))
    if len(ordered) < 5:
        return 0
    return ordered[4]
