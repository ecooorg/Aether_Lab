def kth_distinct_l0(values):
    unique_vals = []
    for v in values:
        found = False
        for u in unique_vals:
            if u == v:
                found = True
        if not found:
            unique_vals.append(v)
    if len(unique_vals) < 1:
        return 0
    unique_vals.sort()
    return unique_vals[0]
