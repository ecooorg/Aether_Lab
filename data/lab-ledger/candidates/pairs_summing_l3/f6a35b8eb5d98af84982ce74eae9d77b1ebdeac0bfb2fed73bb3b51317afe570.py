def pairs_summing_l3(values):
    """Number of index pairs i < j with values[i] + values[j] == 11."""
    return sum(values[i] + values[j] == 11 for i in range(len(values)) for j in range(i + 1, len(values)))
