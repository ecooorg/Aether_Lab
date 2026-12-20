def distinct_windows_l0(values):
    """Number of runs of 2 consecutive values that are all different; 0 if the list has fewer than 2 values."""
    return sum(1 for i in range(len(values) - 1) if values[i] != values[i + 1])
