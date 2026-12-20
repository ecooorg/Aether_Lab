def drops_by_l0(values):
    """Number of index pairs i < j with values[i] - values[j] >= 1."""
    count = 0
    s = sorted(values)
    for i, x in enumerate(values):
        for y in values[i + 1:]:
            if x > y:
                count = count + 1
    return count
