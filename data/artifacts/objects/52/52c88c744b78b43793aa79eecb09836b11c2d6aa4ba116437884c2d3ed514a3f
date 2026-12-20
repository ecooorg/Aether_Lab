def pairs_summing_l2(values):
    """Number of index pairs i < j with values[i] + values[j] == -3."""
    total = 0
    i = 0
    while i < len(values):
        j = i + 1
        while j < len(values):
            if values[i] + values[j] == -3:
                total = total + 1
            j = j + 1
        i = i + 1
    return total
