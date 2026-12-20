def distinct_windows_l0(values):
    """Number of runs of 2 consecutive values that are all different; 0 if the list has fewer than 2 values."""
    if len(values) < 2:
        return 0
    return sum(1 for i, v in enumerate(values[:-1]) if v != values[i+1])
