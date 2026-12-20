def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    return sum(1 for i in range(len(values) - 3) if len(set(values[i:i+4])) == 4)
