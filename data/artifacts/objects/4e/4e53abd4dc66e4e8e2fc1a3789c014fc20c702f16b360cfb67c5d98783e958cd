def pairs_summing_l2(values):
    """Number of index pairs i < j with values[i] + values[j] == -3."""
    total = 0
    seen = []
    for x in values:
        target = -3 - x
        matches = 0
        for s in seen:
            if s == target:
                matches = matches + 1
        total = total + matches
        seen.append(x)
    return total
