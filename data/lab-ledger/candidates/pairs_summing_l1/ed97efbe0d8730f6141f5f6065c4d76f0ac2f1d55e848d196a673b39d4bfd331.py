def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    return sum(values[i] + values[j] == 5 for i in range(len(values)) for j in range(i + 1, len(values)))
