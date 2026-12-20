def drops_by_l1(values):
    """Number of index pairs i < j with values[i] - values[j] >= 3."""
    count = 0
    seen = []
    for x in values:
        for prev in seen:
            if prev - x >= 3:
                count += 1
        seen.append(x)
    return count
