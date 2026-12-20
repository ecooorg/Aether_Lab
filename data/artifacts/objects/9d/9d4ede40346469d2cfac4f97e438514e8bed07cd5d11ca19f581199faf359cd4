def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    count = 0
    for i in range(len(values) - 3):
        w = values[i:i+4]
        if len(set(w)) == 4:
            count += 1
    return count
