def pairs_summing_l2(values):
    """Number of index pairs i < j with values[i] + values[j] == -3."""
    counts = []
    total = 0
    for x in values:
        target = -3 - x
        for y in counts:
            if y == target:
                total = total + 1
        counts.append(x)
    return total
