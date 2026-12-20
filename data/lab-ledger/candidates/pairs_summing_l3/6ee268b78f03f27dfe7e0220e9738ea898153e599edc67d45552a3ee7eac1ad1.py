def pairs_summing_l3(values):
    """Number of index pairs i < j with values[i] + values[j] == 11."""
    counts = [0] * 2001
    offset = 1000
    total = 0
    for x in values:
        y = 11 - x
        if 0 <= y + offset <= 2000:
            total += counts[y + offset]
        if 0 <= x + offset <= 2000:
            counts[x + offset] += 1
    return total
