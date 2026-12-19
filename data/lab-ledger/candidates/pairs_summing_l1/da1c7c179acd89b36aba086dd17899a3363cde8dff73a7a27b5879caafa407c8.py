def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    total = 0
    n = len(values)
    for i in range(n):
        for j in range(i + 1, n):
            if values[i] + values[j] == 5:
                total += 1
    return total
