def drops_by_l2(values):
    """Number of index pairs i < j with values[i] - values[j] >= 6."""
    sorted_seen = []
    count = 0
    for x in values:
        target = x + 6
        for prev in sorted_seen:
            if prev >= target:
                count = count + 1
        sorted_seen.append(x)
    return count
