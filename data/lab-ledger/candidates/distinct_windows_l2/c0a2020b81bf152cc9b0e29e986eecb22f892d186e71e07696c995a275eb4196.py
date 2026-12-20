def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    if len(values) < 4:
        return 0
    return sum(
        1 for i in range(len(values) - 3)
        if values[i] != values[i+1]
        and values[i] != values[i+2]
        and values[i] != values[i+3]
        and values[i+1] != values[i+2]
        and values[i+1] != values[i+3]
        and values[i+2] != values[i+3]
    )
