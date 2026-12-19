def pairs_summing_l3(values):
    """Number of index pairs i < j with values[i] + values[j] == 11."""
    total = 0
    seen = []
    for x in values:
        needed = 11 - x
        for s in seen:
            if s == needed:
                total += 1
        seen.append(x)
    return total
