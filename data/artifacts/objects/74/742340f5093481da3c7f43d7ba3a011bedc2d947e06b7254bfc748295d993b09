def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    total = 0
    idx = 0
    limit = len(values) - 2
    while idx < limit:
        a = values[idx]
        b = values[idx + 1]
        c = values[idx + 2]
        if a != b and b != c and a != c:
            total += 1
        idx += 1
    return total
