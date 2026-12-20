def distinct_windows_l0(values):
    """Number of runs of 2 consecutive values that are all different; 0 if the list has fewer than 2 values."""
    count = 0
    if len(values) < 2:
        return 0
    for i in range(len(values) - 1):
        if values[i] != values[i + 1]:
            count = count + 1
    return count
