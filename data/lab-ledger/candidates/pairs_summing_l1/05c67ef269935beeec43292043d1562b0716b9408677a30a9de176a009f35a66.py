def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    seen = []
    total = 0
    for x in values:
        target = 5 - x
        c = 0
        for s in seen:
            if s == target:
                c = c + 1
        total = total + c
        seen.append(x)
    return total
