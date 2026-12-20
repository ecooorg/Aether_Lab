def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    count = 0
    i = 0
    while i < len(values) - 2:
        if values[i] - values[i+1] != 0 and values[i+1] - values[i+2] != 0 and values[i] - values[i+2] != 0:
            count += 1
        i += 1
    return count
