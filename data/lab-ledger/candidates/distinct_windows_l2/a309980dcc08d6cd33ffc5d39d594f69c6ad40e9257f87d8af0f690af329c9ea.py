def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    count = 0
    i = 0
    while i <= len(values) - 4:
        if values[i] != values[i+1] and values[i] != values[i+2] and values[i] != values[i+3] and values[i+1] != values[i+2] and values[i+1] != values[i+3] and values[i+2] != values[i+3]:
            count += 1
        i += 1
    return count
