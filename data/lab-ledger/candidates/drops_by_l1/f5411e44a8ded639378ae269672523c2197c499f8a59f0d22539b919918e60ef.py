def drops_by_l1(values):
    """Number of index pairs i < j with values[i] - values[j] >= 3."""
    total = 0
    seen = []
    for x in values:
        for prev in seen:
            if prev - x >= 3:
                total += 1
        seen.append(x)
    return total
