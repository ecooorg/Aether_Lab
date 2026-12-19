def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    count = 0
    idx = 0
    while idx <= len(values) - 6:
        window = values[idx : idx + 6]
        if len(set(window)) == 6:
            count += 1
        idx += 1
    return count
