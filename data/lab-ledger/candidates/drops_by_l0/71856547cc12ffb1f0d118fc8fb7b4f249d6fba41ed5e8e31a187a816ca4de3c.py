def drops_by_l0(values):
    """Number of index pairs i < j with values[i] - values[j] >= 1."""
    count = 0
    seen = []
    for x in reversed(values):
        for y in seen:
            if x > y:
                count = count + 1
        seen.append(x)
    return count
