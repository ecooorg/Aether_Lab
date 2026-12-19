def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    count = 0
    i = 0
    while i < len(values) - 2:
        x = values[i]
        y = values[i+1]
        z = values[i+2]
        if x != y and y != z and x != z:
            count += 1
        i += 1
    return count
