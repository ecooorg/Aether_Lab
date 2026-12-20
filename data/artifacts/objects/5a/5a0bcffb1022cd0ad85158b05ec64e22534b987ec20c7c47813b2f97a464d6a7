def drops_by_l2(values):
    """Number of index pairs i < j with values[i] - values[j] >= 6."""
    count = 0
    n = len(values)
    for i in range(n):
        vi = values[i]
        for j in range(i + 1, n):
            if vi - values[j] >= 6:
                count += 1
    return count
