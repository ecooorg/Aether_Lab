def pairs_summing_l3(values):
    """Number of index pairs i < j with values[i] + values[j] == 11."""
    seen = []
    total = 0
    for x in values:
        needed = 11 - x
        c = 0
        for y in seen:
            if y == needed:
                c += 1
        total += c
        seen.append(x)
    return total
