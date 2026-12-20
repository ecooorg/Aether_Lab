def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    count = 0
    if len(values) >= 6:
        for i in range(len(values) - 5):
            window = values[i : i + 6]
            if len(set(window)) == 6:
                count += 1
    return count
