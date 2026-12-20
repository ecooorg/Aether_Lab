def pairs_summing_l2(values):
    """Number of index pairs i < j with values[i] + values[j] == -3."""
    total = 0
    length = len(values)
    for i in range(length):
        x = values[i]
        for j in range(i + 1, length):
            if x + values[j] == -3:
                total = total + 1
    return total
