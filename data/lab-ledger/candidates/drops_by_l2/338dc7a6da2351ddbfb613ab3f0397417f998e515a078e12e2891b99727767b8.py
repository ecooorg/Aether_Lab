def drops_by_l2(values):
    """Number of index pairs i < j with values[i] - values[j] >= 6."""
    s = sorted(values)
    n = len(values)
    count = 0
    j = 0
    for i in range(n):
        while j < n and s[i] - s[j] >= 6:
            j = j + 1
        count = count + j
    
    total = 0
    for i in range(n):
        for k in range(i + 1, n):
            if values[i] - values[k] >= 6:
                total = total + 1
    return total
