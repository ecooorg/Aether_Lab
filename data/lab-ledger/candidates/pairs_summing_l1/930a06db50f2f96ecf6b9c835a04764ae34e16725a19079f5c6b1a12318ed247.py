def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    seen = []
    total = 0
    for x in values:
        target = 5 - x
        for s in seen:
            if s == target:
                total = total + 1
        seen.append(x)
    return total
