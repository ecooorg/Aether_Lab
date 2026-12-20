def drops_by_l2(values):
    """Number of index pairs i < j with values[i] - values[j] >= 6."""
    total = 0
    stream = []
    for val in values:
        limit = val + 6
        for old in stream:
            if old >= limit:
                total += 1
        stream.append(val)
    return total
