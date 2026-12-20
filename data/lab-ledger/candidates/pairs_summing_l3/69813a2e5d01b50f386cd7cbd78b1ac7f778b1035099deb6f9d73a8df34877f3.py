def pairs_summing_l3(values):
    """Number of index pairs i < j with values[i] + values[j] == 11."""
    seen = []
    count = 0
    for x in values:
        target = 11 - x
        for y in seen:
            if y == target:
                count = count + 1
        seen.append(x)
    return count
