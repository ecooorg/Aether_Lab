def drops_by_l0(values):
    """Number of index pairs i < j with values[i] - values[j] >= 1."""
    sorted_v = []
    inv = 0
    for x in values:
        l = 0
        r = len(sorted_v)
        while l < r:
            m = (l + r) // 2
            if sorted_v[m] <= x:
                l = m + 1
            else:
                r = m
        inv = inv + (len(sorted_v) - l)
        sorted_v.append(x)
        sorted_v.sort()
    return inv
