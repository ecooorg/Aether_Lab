def pairs_summing_l2(values):
    """Number of index pairs i < j with values[i] + values[j] == -3."""
    counts = []
    seen = []
    for x in values:
        target = -3 - x
        c = 0
        for s in seen:
            if s == target:
                c = c + 1
        counts.append(c)
        seen.append(x)
    total = 0
    for c in counts:
        total = total + c
    return total
