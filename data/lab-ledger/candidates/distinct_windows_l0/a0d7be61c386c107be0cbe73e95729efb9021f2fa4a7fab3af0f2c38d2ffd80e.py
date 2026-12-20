def distinct_windows_l0(values):
    """Number of runs of 2 consecutive values that are all different; 0 if the list has fewer than 2 values."""
    if len(values) < 2:
        return 0
    count = 0
    i = 0
    while i < len(values) - 1:
        if values[i] != values[i + 1]:
            count += 1
        i += 1
    return count
