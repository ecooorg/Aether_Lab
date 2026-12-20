def drops_by_l1(values):
    """Number of index pairs i < j with values[i] - values[j] >= 3."""
    count = 0
    n = len(values)
    for i in range(n):
        for j in range(i + 1, n):
            if values[i] - values[j] >= 3:
                count += 1
    return count
