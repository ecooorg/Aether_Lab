def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    return sum(1 for i, a in enumerate(values[:-2]) if a != values[i+1] and values[i+1] != values[i+2] and a != values[i+2])
