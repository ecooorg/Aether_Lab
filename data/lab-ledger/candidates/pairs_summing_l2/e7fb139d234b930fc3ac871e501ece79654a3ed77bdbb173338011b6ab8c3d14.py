def pairs_summing_l2(values):
    """Number of index pairs i < j with values[i] + values[j] == -3."""
    counts = []
    total = 0
    for x in values:
        target = -3 - x
        c = 0
        for y in counts:
            if y == target:
                c = c + 1
        total = total + c
        counts.append(x)
    return total
