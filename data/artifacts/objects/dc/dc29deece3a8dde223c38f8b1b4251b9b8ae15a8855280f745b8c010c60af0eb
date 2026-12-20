def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    c = 0
    for i in range(len(values) - 5):
        s = values[i : i + 6]
        if (
            s[0] != s[1] and s[0] != s[2] and s[0] != s[3] and s[0] != s[4] and s[0] != s[5]
            and s[1] != s[2] and s[1] != s[3] and s[1] != s[4] and s[1] != s[5]
            and s[2] != s[3] and s[2] != s[4] and s[2] != s[5]
            and s[3] != s[4] and s[3] != s[5]
            and s[4] != s[5]
        ):
            c += 1
    return c
