def drops_by_l2(values):
    """Number of index pairs i < j with values[i] - values[j] >= 6."""
    count = 0
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[i] - values[j] >= 6:
                count += 1
    return count
