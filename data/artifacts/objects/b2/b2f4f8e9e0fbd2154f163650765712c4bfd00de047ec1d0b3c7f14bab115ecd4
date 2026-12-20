def drops_by_l0(values):
    """Number of index pairs i < j with values[i] - values[j] >= 1."""
    return sum(values[i] > values[j] for i in range(len(values)) for j in range(i + 1, len(values)))
