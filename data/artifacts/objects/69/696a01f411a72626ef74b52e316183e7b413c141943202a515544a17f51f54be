def drops_by_l2(values):
    """Number of index pairs i < j with values[i] - values[j] >= 6."""
    count = 0
    seen = []
    for x in values:
        target = x + 6
        for prev in seen:
            if prev >= target:
                count += 1
        seen.append(x)
    return count
