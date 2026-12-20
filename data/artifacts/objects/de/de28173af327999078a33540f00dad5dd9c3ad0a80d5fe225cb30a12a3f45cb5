def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    count = 0
    for a, b, c in [values[i:i+3] for i in range(len(values) - 2)]:
        if a != b and b != c and a != c:
            count += 1
    return count
