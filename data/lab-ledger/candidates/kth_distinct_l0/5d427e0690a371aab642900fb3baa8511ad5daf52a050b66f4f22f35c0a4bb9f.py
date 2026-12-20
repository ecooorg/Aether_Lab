def kth_distinct_l0(values):
    return sorted(list(set(values)))[0] if len(set(values)) >= 1 else 0
