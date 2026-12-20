def drops_by_l3(values):
    """Number of index pairs i < j with values[i] - values[j] >= 10."""
    count = 0
    n = len(values)
    for i in range(n):
        vi = values[i]
        for j in range(i + 1, n):
            if vi - values[j] >= 10:
                count = count + 1
    return count
