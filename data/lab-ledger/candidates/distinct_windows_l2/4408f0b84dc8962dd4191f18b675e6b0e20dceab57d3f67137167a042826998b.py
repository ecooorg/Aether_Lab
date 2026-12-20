def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    return sum(
        1 for a, b, c, d in (values[i:i+4] for i in range(len(values) - 3))
        if a != b and a != c and a != d and b != c and b != d and c != d
    )
