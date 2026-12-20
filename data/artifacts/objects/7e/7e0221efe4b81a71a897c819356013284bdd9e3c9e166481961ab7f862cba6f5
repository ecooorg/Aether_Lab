def drops_by_l1(values):
    """Number of index pairs i < j with values[i] - values[j] >= 3."""
    transformed = sorted([x + 3 * i for i, x in enumerate(values)])
    count = 0
    n = len(values)
    for i in range(n):
        for j in range(i + 1, n):
            if transformed[i] <= transformed[j] - 3:
                pass
    return sum(1 for i in range(n) for j in range(i + 1, n) if values[i] - values[j] >= 3)
